# Series agregadas que vienen de la API de un proveedor

Cuando el panel pinta una serie diaria que no calculas tú sino que pides agregada a un
proveedor (analítica, métricas, facturación, RUM), la serie puede **mentir sin dar error**:
la API responde 200, el script no falla, y los días recientes salen a 0.

Eso no es «no hay tráfico». Es «la consulta no trajo esos días». La diferencia importa
porque el panel lo pinta como una caída y alguien toma una decisión sobre un dato falso.

## La regla

> **Una serie con ceros donde debería haber datos es un dato roto hasta que se demuestre lo
> contrario.** Antes de creerte el cero, comprueba que la consulta pedía lo que crees y que
> devolvió lo que pedías.

## Sospecha: día a día, no en total

El total de la ventana puede cuadrar y la serie estar cortada. Mira siempre **el último día
con datos** además de la suma:

```python
ultimo = max(d for d, v in mapa.items() if v > 0)
print("días con datos:", sum(1 for v in mapa.values() if v),
      "/", len(mapa), "| último:", ultimo, "| total:", sum(mapa.values()))
```

Si «último día con datos» va muy por detrás de hoy y el total parece razonable, no es latencia
de ingesta: es truncación de la consulta. Distínguelo pidiendo **un día suelto** que la serie
da por cero — si la consulta puntual sí devuelve visitas, la ventana es la culpable.

## Arreglo: trocear la ventana

Una sola consulta de N días sobre un `*Groups` / `group by date` puede devolver los días
antiguos y cortar los recientes. Trocea en ventanas cortas y fusiona en un dict; es barato
y elimina el truncamiento:

```python
VENTANA = 7                     # no subir sin volver a comprobar contra la API
mapa = {}
fin = hoy
while fin >= hoy - timedelta(days=dias - 1):
    ini = max(fin - timedelta(days=VENTANA - 1), hoy - timedelta(days=dias - 1))
    filas = consultar(ini.strftime("%Y-%m-%dT00:00:00Z"),
                      fin.strftime("%Y-%m-%dT23:59:59Z"), "date", "date_ASC", 5000)
    for fecha, visitas in agrupar(filas, "date"):
        mapa[fecha] = mapa.get(fecha, 0) + int(visitas)
    fin = ini - timedelta(days=1)
```

Deja escrito en el docstring **por qué** está troceado y qué se comprobó. Sin esa nota, una
sesión futura lo «simplifica» a una query única y reintroduce el bug. Verifica el arreglo con
la prueba de antes/después: el total debe **subir** y el último día con datos debe acercarse.

## Otras dos trampas del mismo tipo

- **`orderBy` no arregla el truncamiento.** Cambiar `date_ASC` por `date_DESC` devuelve el
  mismo conjunto (solo reordenado). Si sospechas corte, trocea; no reordenes.
- **`sum { campo }` puede devolver muestras incoherentes** mientras `count` responde bien.
  Prefiere `count` y usa el `sum` solo como fallback, no al revés.

## Verificar el efecto real: navegador, no `curl`

Los endpoints de ingesta (beacons, pixels) rechazan peticiones sintéticas fuera de un
navegador real por diseño — 404/403 a `curl -X POST` **no significa que esté roto**. Valida con
navegador y las trazas del propio navegador:

```javascript
performance.getEntriesByType('resource')
  .filter(r => r.name.includes('/cdn-cgi/rum'))
  .map(r => ({url: r.name, status: r.responseStatus, dur: Math.round(r.duration)}))
```

Y cuenta **etiquetas y peticiones**: un script que el JS inyecta al vuelo y que el prerender
escribe en el HTML estático acaba duplicado si no hay guarda (`if (document.querySelector('script[src="'+src+'"]')) return;`),
con el resultado de contar cada visita dos veces.

## Pitfall de entorno: la credencial exportada enmascara la del `.env`

Un `cargar_env()` que no pisa lo ya presente (`if clave not in os.environ`) hace que una
variable exportada en el shell **gane** a la del `.env` del repo. Síntoma: autenticación
correcta para unas rutas y 403 en otras, o «no encuentro el recurso» que no cuadra con un
token que funciona.

Antes de depurar permisos, comprueba la precedencia:

```bash
printenv MI_VARIABLE >/dev/null && echo 'MI_VARIABLE exportada: pisa al fichero de secretos'   # comprueba por nombre, no enumeres todo el entorno
env -u LA_VARIABLE python scripts/el_script.py                  # fuerza el valor del .env
```

Y cuando una consulta falla por credencial, **no la reintentes 5 veces × 6 dimensiones**:
un fallo de auth es determinista y multiplica el tiempo de espera del script hasta el
timeout. Distingue auth (falla al momento, corta) de intermitencia (reintenta).
