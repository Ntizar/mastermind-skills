---
name: gobierno-del-dato
version: "1.0.0"
description: "Usar al crear o heredar un proyecto con datos propios."
tags: [architecture, data, governance, sqlite, tech-debt, verification, mastermind]
license: MIT
---

# Gobierno del dato y deuda tecnica

**Se activa** en un proyecto que va a producir o consumir datos propios (estado del sistema,
salud, metricas, informes, backtests, registros de ejecucion) o al **heredar** uno que ya los
tiene: antes de anadir features, se ordena el dato. Sintomas que lo disparan: *"creo que esta
parte de las bases de datos deberiamos trabajarla mejor"*, *"¿como se que esto no miente?"*,
*"¿de donde sale este numero?"*.

**NO se activa** para: un HTML de una sola pieza sin estado, o un script de un solo uso.

## Cuándo usar

Usa al crear o heredar un proyecto con datos propios.

## La regla madre

> **Un dato con dueno no se copia: se llama.**

Si el mismo valor (una ruta, un id, un umbral, un recuento) aparece en dos ficheros, uno de los
dos ya esta mintiendo. Y si el mismo artefacto lo escriben dos sitios, tienes dos versiones de
la verdad.

Corolario: **una tabla por concepto y una puerta por dato.**

## Cruzar por código, nunca por nombre

**La llave de un cruce es un identificador oficial, no el texto.** Los nombres llevan artículos,
acentos, idiomas cooficiales, orden invertido («Coruña, A») y homónimos entre provincias. Un cruce por
nombre no falla: **pierde registros en silencio** y el total sigue pareciendo razonable — un cruce así
perdía 134.000 habitantes y dejaba 252 filas con el dato de otro año, sin un solo error.

1. **Se cruza por el código que publica el organismo** (INE de 5 dígitos, NUTS, LAU_ID, `cod_demar`,
   ISO). Si la fuente no da código, **se busca otra fuente que sí lo dé** antes de recurrir al nombre —
   normalmente existe la misma tabla en otro formato que lo incluye.
2. **El nombre se normaliza y se guarda como campo** (`nombre_norm`: sin acentos, sin artículos ni
   preposiciones, minúsculas) para **buscar y mostrar**. Nunca como llave. Y no se pinta como dato: es
   andamiaje, va en la lista de campos ocultos de la ficha.
3. **Un homónimo no se resuelve por heurística.** Si dos filas comparten nombre con valores distintos,
   no se elige una: se marca `ambiguo` y se declara. Estimar el valor de una para tapar el hueco
   arruina la tabla entera.
4. **Cada valor viaja con su año y su fuente en la misma fila** (`poblacion` + `anio_poblacion` +
   `poblacion_fuente`). Un dato sin fecha no es un dato, y comparar dos tablas de años distintos
   produce un desvío del 3-5 % que se lee como error de dato cuando es de calendario: comprobar el año
   **antes** de restar.
5. **Puerta**: toda fila con código de formato válido, año no vacío y cero códigos sin dato. Lo que
   falte se lista **por código**, no se rellena.
6. **El cuadre se hace por dos caminos y al mismo año**: suma de las filas por unidad superior (provincia,
   demarcación) contra el total que publica el organismo para esa unidad. Si no cuadra, el fallo está en
   el cruce, no en la fuente.
7. **Cuando la relación es de muchos a muchos, se guarda entera y con peso.** Un código postal **no es un
   municipio**: hay CP que bañan dos o tres términos y municipios con decenas de CP. No se elige «el
   municipio del CP» ni «el primero que devuelva la API» —ese atajo puso Tres Cantos como Madrid y
   Collado Villalba como Galapagar—: se guardan **todas** las parejas con su recuento (p. ej.
   `n_direcciones`), la de más peso marcada como **principal** y el resto declarado en la misma fila. La
   regla vale para cualquier cruce N:M (demarcación ↔ municipio, provincia ↔ isla, CP ↔ municipio):
   tabla de parejas con peso, nunca un campo suelto con el «representante».
8. **Un código no es una cifra.** `05184` no se convierte en `5.184` ni pierde el cero: los campos que
   son código (`cod_*`, `id`, `slug`) se pintan como texto literal, sin separador de miles, y al leer se
   normalizan con `zfill(n)` solo si el ancho es fijo. Un formateador numérico genérico en la ficha rompe
   identificadores de forma invisible: el número sigue pareciendo plausible y ya no casa con la fuente.

## Heredar el código de la unidad superior (por geometría, no a ojo)

Un punto (embalse, planta, cámara, subestación) **está dentro** de un municipio, y si el municipio tiene
código y padrón el punto tiene que decirlo solo: es el caso concreto de «el mismo dato en dos sitios se
normaliza siempre». Se resuelve con una unión espacial contra el polígono oficial y **el resultado es un
código**, no un texto.

1. **Rejilla espacial antes del bucle.** Indexar las unidades por celdas de ~0,125° con su bbox y hacer
   el ray-casting solo contra los candidatos de la celda. Sin rejilla, 38.000 puntos contra 8.000
   polígonos no termina; con ella, **~2 s** para todo el parque de capas.
2. **En polígonos y líneas, el centroide de la envolvente**, y se declara en el recibo que se usó así (un
   tendido no «está» en un término, lo cruza).
3. **Lo que no encaja queda `null` y se nombra** (puntos en el agua, en la costa, entre términos, en otro
   país). El municipio «más cercano» es un dato inventado que nadie puede detectar después.
4. **Puerta por capa, con umbral que depende del tamaño**: encaje ≥ 95 % solo donde hay 20+ puntos —con 5
   registros, dos centroides fuera de término son el dato, no un fallo— y el contador de sin encajar
   visible en el recibo.
5. **Heredar el valor sin su procedencia es medio trabajo**: el punto se queda con `cod_ine`, nombre,
   provincia, población y **año del padrón**, y la ficha lo pinta en el pie (`municipio: INE 05184 ·
   padrón 2025`). Un número de habitantes sin año es un número que no se puede usar.

## Las 6 piezas (contrato minimo)

1. **Dueno de constantes** (`scripts/constantes.py`): rutas, umbrales, ids. Nadie mas escribe
   literales. El punto de entrada es el UNICO que sabe donde esta el repo.
2. **Un almacen con esquema** (`estado.db`, SQLite: un fichero, sin servidor, consultable).
   Tablas por concepto, no por pantalla:
   - sujeto (`proyecto`), medida (`verificacion` + `check_result`), politica (`deuda`),
     pruebas (`test_run`), entorno (`cron_estado`), publicaciones (`publicacion`).
   - **Fuera del repo** (como ChromaDB): una DB binaria en git es ruido, y escribir en
     `data/` ensucia el arbol (el check de git se acusa a si mismo).
3. **Un escritor** por tipo de medida (`ingerir_*`). Nadie mas abre la DB. Idempotente: clave
   natural (`ts` explicito) para importaciones; `huella` de contenido para el resto.
4. **Un lector/consultas** (`consultar_*`, `series`, `deuda_viva`). Las preguntas se responden
   con SQL, no re-parseando JSON con expresiones regulares.
5. **Un exportador** (`snapshot`): vista derivada para el consumidor remoto (el panel detras de
   GitHub no puede abrir la DB). Es un **contrato publicado**: los campos nuevos se ANADEN,
   nunca sustituyen a los que ya lee alguien en produccion.
6. **`verificar()`**: el almacen tambien sabe ponerse rojo (verificaciones sin checks, deuda
   del baseline sin registrar, series con ts desordenados).

## Deuda tecnica con fecha (no una lista de TODO)

- **Politica vs medida.** Lo que aceptamos como deuda es POLITICA (`health-baseline.json`,
  editable a mano); lo que paso es MEDIDA (la DB). Mezclarlas impide responder la unica
  pregunta que importa: *"¿desde cuando arrastramos esto?"*.
- **Ratchet.** El verificador nace VERDE congelando la deuda conocida y solo grita por la
  NUEVA. Un verificador que arranca en rojo se ignora en una semana.
- **Tres estados, no dos.** `congelada` (viva), `saldada` (ya pasa, se conserva el registro) y
  **`sin_verificar`** (omitida o desconocida). **Un check omitido NO es un verde**: no puede
  saldar una deuda (hay checks que no se pueden comprobar sin `gh`/PowerShell/red).
- **Antiguedad y frecuencia.** `desde` (primera congelacion) + `veces_rojo` responden *"que nos
  duele de verdad"* mejor que cualquier lista ordenada a mano.
- **Quien toca el artefacto lo publica** (si el publicador regenera `index.json`, tambien lo
  commitea).

## Anti-patrones (los cinco ya pagados)

- **Lectura a mano en un one-off** (`python -c "..."` cosiendo 4 JSON): el dato acaba teniendo
  4 formas y 4 criterios. Se lee por su puerta. (Ademas esos comandos anidados los bloquea el
  escaner de seguridad, y con razon.)
- **Codigo vivo fuera de control de versiones** (script en `scripts/` (directorio vivo del agente) con una copia
  vieja en el repo): dos versiones, una mintiendo. El codigo al repo; el cron usa un puente de
  ~20 lineas (mismo patron que `invariantes-vm.sh`).
- **Un valor en 5 sitios** (la ruta del venv): el dia que cambie uno, cuatro mienten callados.
- **Serie con ruido** (24 partes identicos al dia): `solo_si_cambia` con `huella` + ventana.
  Una serie llena de ruido deja de ser una serie.
- **Copiar valores cuyo dueno es otro servicio** (un id de cron en un skill): la doc llama a la
  fuente (`hermes cron list`), no copia el id.
- **Serie que viene agregada de fuera y trae ceros donde habia datos.** El total cuadra, el
  script no falla, y el panel pinta una caida inexistente. Antes de creerte el cero, comprueba
  el ultimo dia con datos y pide un dia suelto: si la consulta puntual devuelve, la ventana esta
  truncando. Receta completa (troceado en ventanas, verificacion en navegador de beacons, y la
  credencial exportada que enmascara el `.env`) en
  `references/series-agregadas-de-proveedor.md`.

## Implantacion por fases (el orden importa)

1. Constantes + almacen + esquema. **Una tarde**, no una semana.
2. Ingesta desde el verificador que YA existe, **sin tocarlo**: es la fuente, se envuelve.
3. Exportador/snapshot manteniendo el contrato del consumidor actual.
4. Consultas que responden las preguntas del panel.
5. Migrar el historico previo a la DB (una vez, idempotente, sin inventar detalle que nunca se
   guardo).
6. `verificar()` + gate: el almacen entra en el ratchet como un check mas.

## Referencia viva

MasterMind lo tiene implementado y verificado (2026-10-12):

- `scripts/constantes.py` — dueno unico de rutas/umbrales.
- `scripts/estado.py` — esquema + `ingerir_*` / `series` / `deuda_viva` / `snapshot` / `verificar`.
- `scripts/publicar-estado.py` — ciclo doctor -> almacen -> snapshot -> publicar (versionado).
- `publicar-estado.py` (directorio vivo del agente) — puente del cron (20 lineas).
- DB: `~/.mastermind/estado.db` (fuera del repo). Snapshot: `data/estado-dashboard.json`.

Sistema de verificacion asociado: `mastermind-system-ops` (doctor, invariantes, ratchet) y
`agent-skill-audit` (auditar que la documentacion no mienta).

## Ficheros de apoyo

- `references/series-agregadas-de-proveedor.md` — como detectar y arreglar una serie diaria que
  viene agregada de una API externa y trae ceros donde habia datos; verificacion de beacons en
  navegador real; precedencia de credenciales (`env` exportado vs `.env` del repo).
