---
name: consultas-duckdb
description: "Usar al consultar CSV/JSON/Parquet grandes (DuckDB medido)."
version: 1.0.0
author: Mastermind
metadata:
  hermes:
    tags: [datos, sql, rendimiento, parquet, wasm]
    related_skills: [openinfraes-refresco, mastermind-system-ops]
---

# Consultas DuckDB — medido en la VM, no de oídas

## Cuándo usar

- Un script de refresco o auditoría tiene que agregar un fichero **mayor de ~50 MB** (CSV,
  GeoJSON, JSON de series) y hoy lo hace con pandas cargándolo entero.
- Un visor va a leer el mismo dataset muchas veces y quieres servir menos bytes (Parquet).
- Necesitas SQL **en el navegador** sin backend, sobre un fichero servido por HTTP.
- Alguien (un tuit, un post) promete cifras de velocidad y hay que comprobarlas con datos
  propios antes de adoptar nada.

Lo que sigue son números medidos el 25-11-2026 en la VM pequeña (2 vCPU, 3,9 GB), no benchmarks
de folleto.

DuckDB es SQL en proceso: le apuntas a un fichero y consultas, sin servidor y sin cargarlo
entero en RAM. Encaja cuando el fichero es grande y solo necesitas un agregado. **No** es la
respuesta a todo: en la VM de 2 vCPU / 3,9 GB la memoria es el cuello, y para ficheros de
menos de ~50 MB pandas empata o gana por arranque.

## Regla de decisión

| Situación | Herramienta |
|---|---|
| Fichero < 50 MB, un agregado, ya en pandas | pandas (no cambies nada) |
| Fichero > 50 MB y quieres un agregado | DuckDB (`read_csv_auto` / `read_json_auto`) |
| El visor o el cron lo va a leer muchas veces | **Parquet horneado** (10-30× menos bytes) |
| Consulta en el navegador sin backend | duckdb-wasm + Parquet por HTTP |

## Medidas reales (25-11-2026, VM pequeña 2 vCPU / 3,9 GB)

Datos: `datos/carburantes.geojson` (11.443 gasolineras reales) → CSV de
215,7 MB / 1.556.248 filas (filas reales replicadas ×136 para llegar a escala: es un test de
throughput, no un dataset real de ese tamaño). Consulta: filtro de texto parcial + count +
avg + sum + group by, como la del tuit de @beco.

- **DuckDB 2.0.1**: total **0,78-1,23 s** · carga 0,04-0,05 s · query **0,38-0,69 s** · **200-230 MB**
- **pandas 3.1.1**: total **3,06-3,61 s** · carga 1,3-1,5 s · query 0,27-0,38 s · **504 MB**

Lectura: la ganancia está en la **carga** (DuckDB no materializa), no en la agregación; y bajar
de 504 a 230 MB de RAM es lo que importa en una VM de 3,9 GB. Pandas no es lento agregando:
`str.contains` vectorizado va igual de bien.

Con Parquet (mismo contenido, ZSTD): conversión **1,44 s**, query **0,031 s** (~12× menos que
CSV). La compresión 33× de ese test está inflada por filas repetidas; con datos reales cuenta
4-8×. En la nube del tuit (1,7 GB / 18M líneas en 0,4 s) hace falta NVMe + Parquet + caché
caliente; aquí 1,7 GB de CSV serían ~3-5 s, y sigue valiendo la pena.

WASM (duckdb-wasm 1.29, HTTP range requests, Chrome headless del VM):
21 MB / 145k filas → arranque 1,12 s, query **0,61 s**; 216 MB / 1,56M filas → query **2,85 s**;
el Parquet de 6,6 MB → query **1,83 s**. Resultados idénticos a Python (medias ±5e-5).

## Receta Python (la buena)

```python
import duckdb
con = duckdb.connect()
con.execute("SET threads=2")            # 2 vCPU: más hilos solo añaden cola
con.execute("SET memory_limit='2GB'")   # sin esto se cree un servidor y se come la VM
con.execute("CREATE VIEW t AS SELECT * FROM read_csv_auto('datos.csv', header=true)")
filas = con.execute("""
    SELECT provincia, count(*) n, round(avg(gasolina95),4) media, round(sum(gasoleo_a),2) total
    FROM t WHERE rotulo ILIKE '%REPSOL%' GROUP BY provincia ORDER BY n DESC
""").fetchall()
```

`CREATE VIEW` (no tabla) es la clave: no copia nada, se evalúa al consultar.

## Hornear Parquet en el cron

```python
con.execute("COPY (SELECT * FROM read_csv_auto('x.csv', header=true)) "
            "TO 'x.parquet' (FORMAT PARQUET, COMPRESSION ZSTD)")
```

Una vez por refresco, no por consulta. El JS del visor no cambia: `FROM 'x.parquet'` funciona
igual que con CSV. Es la palanca más rentable para datos que se sirven por HTTP.

## Receta WASM (consulta en el navegador, sin backend)

Plantilla lista: `templates/wasm.html`. Puntos que se rompen si los cambias:

- `selectBundle(getJsDelivrBundles())` + worker por **Blob** con `importScripts` (el worker
  cross-origin no arranca de otra forma).
- `db.registerFileURL(nombre, url, DuckDBDataProtocol.HTTP, false)` y luego `FROM 'nombre'`.
- El fichero **debe servirse por HTTP** (`python -m http.server`), no `file://`: sin range
  requests no hay lectura parcial.
- Para móvil, Parquet obligatorio: los 2,85 s del CSV de 216 MB son tráfico, no CPU.

## Trampas que ya nos han costado tiempo

- **`pip` no existe en `~/.mastermind/venv`**. Instalar con `uv`: `uv venv /tmp/x && uv pip
  install --python /tmp/x/bin/python duckdb pandas`. `uv` está en `/usr/local/bin`.
- **El driver de Playwright se cae** (`Connection closed while reading from the driver`) con el
  `chrome-headless-shell` suelto de `~/.cache/chrome`. Para verificar una página con JS, usar el
  navegador del agente (`browser_exec`) y esperar a `window.__bench`; no pelearse con el driver.
- **`chrome --dump-dom` devuelve «arrancando…»**: no espera a módulos ES ni a la red, aunque
  pongas `--virtual-time-budget`.
- **`http.server` en 127.0.0.1 no se ve desde otro PC de la red**: es para pruebas dentro del VM.
- **No comparar DataFrames con `!=` entre índices distintos** (pandas 3 lanza
  `Can only compare identically-labeled Series objects`): ordenar, `reset_index` y comparar arrays.
- **`hash()` de Python no sirve como huella** entre procesos (`PYTHONHASHSEED` aleatorio):
  comparar los valores, no el hash.
- **Un solo pase es una anécdota**: medir siempre 2 pasadas por motor y reportar la horquilla.
  La primera pasada paga disco; la segunda, caché.

## Verificación antes de decir «listo»

1. Mismo resultado con los dos motores: provincias iguales, conteos iguales, medias ±1e-4.
2. Reportar horquilla de 2 pasadas, no la mejor.
3. Si es para el navegador: leer `window.__bench` en un navegador real, no confiar en el `curl`.

## Cuándo revisar este skill

No es doctrina, es la mejor herramienta que teníamos el 25-11-2026. Revisar si aparece algo
mejor para estos tres casos, que son los que duelen: (1) agregados sobre ficheros que no caben
en RAM; (2) SQL en el navegador sobre datos servidos por HTTP; (3) conversión barata de los
formatos que ya usamos (CSV/GeoJSON/Parquet). Candidatos a comparar cuando toque: Polars
(LazyFrame, muy rápido en un hilo), DataFusion, y `duckdb` con extensiones espaciales para
GeoJSON. Si se cambia, medir con `scripts/bench-duckdb.py` y actualizar la tabla de arriba con
fecha y hardware.
