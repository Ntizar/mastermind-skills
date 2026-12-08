---
name: harness-criterios
description: "Usar antes de una tarea no trivial: fija criterios."
version: "1.2.2"
license: MIT
tags: [criterios, aceptacion, harness, verificacion, human-loop]
metadata:
  hermes:
    tags: [software-development, verificacion, criterios]
    related_skills: [edicion-verificada-de-codigo, reglas-karpathy, human-loop-control]
---

# Harness de criterios — el listón ANTES de ejecutar

## Cuándo usar

- Toda tarea que no sea trivial (más de 3 tool calls o más de 2 ficheros).
- Antes de tocar código, datos, deploy o cualquier cosa cuyo resultado pueda discutirse.
- Cuando el usuario dice «esto tiene que quedar bien» sin decir qué es «bien».

No se usa para un `git status`, una lectura o una respuesta informativa: ahí el coste supera al valor.

## La regla

**Nada se ejecuta sin saber qué lo haría bueno.** Antes de la primera acción se escribe un
contrato de 3-7 criterios observables; el trabajo termina cuando el contrato está en verde,
no cuando a mí me parece que está bien.

Un criterio sirve si se puede **falsar**: «que funcione» no es un criterio; «`doctor --rapido`
sale 0» sí. Si no puedo imaginar el fallo, no es un criterio, es una intención.

## Flujo

1. **Escribir el contrato** (a mano o con el script):
   ```bash
   python3 scripts/harness.py nuevo <slug> "<objetivo>" \
     --criterio "los tests pasan :: python3 scripts/test-doctor.py" \
     --criterio "sin deuda :: python3 scripts/doctor.py --rapido" \
     --criterio "la URL responde y trae cuerpo :: curl -fsS -o /dev/null -w '%{size_download}\n' https://... | grep -qE '^[0-9]{4,}$'")
   ```
   Formato: `texto del criterio :: comando`. Sin `::` queda como criterio manual.

   **Prueba cada comando a mano en el host que hará `check` antes del `nuevo`** — `plan`
   solo muestra los comandos, no los ejecuta; un detalle de host (una ruta, un flag que
   la toolchain local no soporta) deja `check`/`cerrar` en rojo sin que nada esté mal.

   **Plantillas**: `python3 scripts/harness.py plantillas` lista las disponibles;
   `nuevo … --plantilla producto --cifras <md-de-métricas>` inyecta ya los criterios
   de procedencia de cifras, compilación y autotest (para proyectos con web o
   métricas publicables — el detalle está en la skill `calidad-nativebim`).
2. **Enseñarlo antes de ejecutar** cuando la tarea es crítica o toca arquitectura
   (regla del human loop): objetivo + criterios en un mensaje, y ✅ explícito.
3. **Ejecutar** el trabajo.
4. **Verificar**: `python3 scripts/harness.py check <slug>` — ejecuta cada comando y
   actualiza estados. Devuelve 0 solo si todo está en verde.
5. **Cerrar**: `python3 scripts/harness.py cerrar <slug>` — se niega si queda algo rojo.
   Ese «CERRADO» es el recibo.

Los contratos viven en `~/.mastermind/harness/` (fuera del repo: es estado de tarea, no
documentación). `plan <slug>` muestra los comandos sin ejecutarlos; `estado` lista todos
(y marca con ▶ la tarea activa).

## Rutas escribibles y decisiones citadas

Un contrato puede declarar **qué ficheros puede tocar** la tarea y **qué decisiones aplica**:

```bash
python3 scripts/harness.py nuevo <slug> "<objetivo>" \
  --criterio "... :: comando" \
  --ruta "scripts/arnes-git.py" --ruta "notes/**" \
  --decision DEC-01
python3 scripts/harness.py activar <slug>    # el hook ya valida las rutas
python3 scripts/harness.py rutas <slug> --anadir "kit/"   # ampliar a media tarea
python3 scripts/harness.py desactivar        # AL TERMINAR, siempre
```

Con tarea activa, el hook `commit-msg` (`scripts/arnes-git.py`) **bloquea** el commit si
un fichero preparado queda fuera de los globs o si algún criterio está en `fallo`.
`arnes-git.py rutas --staged` enseña qué va a pasar antes de commitear. Sin tarea activa
nada cambia (compatibilidad con crons y commits sueltos).

- Los globs son por segmentos: `scripts/*.py` **no** cruza carpetas; `notas/**` sí.
- Un `DEC-nn` que no exista en `notes/decisiones.md` hace fallar `check` (rc=2).
- Exención: `ARNES_EXENTO=1` salta todo e imprime los motivos. No es para ti, es para
  los bots que empujan a `main` por diseño.

## Cuando el encargo es una auditoría externa

Si el usuario pasa un informe de auditoría (una URL, un PDF, un listado de fallos), **el contrato ya
está escrito**: cada hallazgo es un criterio, y el trabajo no termina hasta que cada uno está cerrado o
declarado abierto con motivo.

1. **Leer el informe ENTERO antes de tocar nada.** Uno de 31.000 caracteres se trunca al extraerlo:
   leer el volcado completo por páginas. Arreglar los tres primeros hallazgos de un informe de seis es
   peor que no empezar: se anuncia «arreglado» y el usuario ve que sigue roto.
2. **Respetar el orden de gravedad que trae el informe**, no el que te apetezca. Una auditoría suele
   ordenar por impacto y a veces dice explícitamente «esto primero, aquello después» (arreglar el
   contrato antes de añadir fuentes). Saltarse ese orden es cómo se construye encima de lo roto.
3. **Verificar el hallazgo antes de arreglarlo.** Los números de la auditoría pueden estar medidos en
   otro momento: uno decía «1-3 días de retraso» y el medido era 30 capas de 73. Si tu medición difiere,
   se dice la tuya y se arregla igual — nunca se copia la cifra del informe al commit.
4. **Un documento de respuesta punto por punto**, con tres estados explícitos: **cerrado** (con cómo se
   comprueba), **declarado** (el problema existe y ahora es visible/medible — p. ej. licencias en
   `pendiente`) y **no hecho, y por qué**. Lo que no se ha hecho no se disimula: la sección «lo que no se
   ha hecho» es lo que hace creíble el resto.
5. **La puerta al validador, no solo el arreglo.** Un hallazgo del tipo «las cifras de la prosa no
   cuadran» no se cierra reescribiendo las cifras: se cierra con un script que las regenere y un `--check`
   que el validador ejecute. Sin la puerta, vuelve en dos commits.

## Cómo se escribe un buen criterio

- **Observable desde fuera**: un comando, un fichero que existe, un HTTP 200 **con cuerpo**, un SHA, un
  recuento que cuadra. No «código limpio» ni «queda bien».
- **Barato de comprobar**: si verificarlo cuesta más que hacerlo, el criterio sobra.
- **Independiente del que lo escribe**: el mismo comando debe dar lo mismo en otra sesión.
  Nada de «lo he mirado y sí».
- **Con estado vivo externo, que el fallo signifique «roto», no «cambió el mercado»**: si la
  verificación toca stock, precios o APIs que cambian solos, el criterio tiene que poder
  ponerse rojo por el TRABAJO y no por el día: haz fallo la estructura (cobertura completa,
  fixtures, ground truth observado) y aviso la divergencia con la vida real. Un criterio que
  mide el mercado queda rojo mañana sin que nadie haya roto nada.
- **Pocos**: 3-7. Más de 7 es una checklist que nadie lee; menos de 3 suele dejar fuera
  el caso que rompe.
- **Con el fallo en mente**: escribe primero el criterio que fallaría si el cambio es humo
  (el test que reproduce el bug, la URL que debe dar 200, el recuento que debe cuadrar).
- **Conversión o migración fiel** (md→xlsx, pdf→texto, importaciones): el criterio es un
  **round-trip** — reconstruye el original a partir del entregable y compara un hash
  registro a registro. Un recuento de filas o «abre sin errores» no prueba que el contenido
  no se alterase.
- **Entregable generado por script** (Excel, HTML, dataset): termina el propio script con
  los asserts del contrato reabriendo el fichero YA GUARDADO desde disco — recuentos
  exigidos, claves/pares que deben existir, etiquetas de cabecera, sumas de agregados.
  Comprobar la variable en memoria no prueba lo que hay en el fichero. Así cada
  regeneración re-verifica sola y el fallo de datos se ve en el mismo turno. La read-back recorre TODA la estructura del entregable (hojas, tablas, celdas de portada), no solo párrafos: contar «N/N secciones tocadas» deja pasar una hoja de control vacía y formato residual pegado en el cuerpo — la verificación que no mira las tablas es teatro de criterios.
- **Separa «el dato está bien» de «el consumidor lo usa».** Un verificador estático sale verde con unos
  datos correctos que la web ignora (perfiles de cota perfectos en el JSON y el visor interpolando entre
  estaciones, o una tabla `andenes.json` recién generada que el render no lee). Son **dos criterios**: uno
  sobre el fichero y otro sobre el código que lo consume (`search_files` del campo en el fuente, o un
  diagnóstico expuesto en el navegador). Con solo el primero se declara listo un producto que no ha cambiado.
- **Un verificador con subcomandos y `rc` vale más que N scripts sueltos.** `python scripts/verificar.py
  datos|encaje|cotas|trazado` (stdlib, sin dependencias) da el mismo comando al contrato, al `check` y a la
  CI, y cada subcomando imprime la métrica con su umbral para que el rojo se lea sin abrir el código.
- **Entregable de texto publicable** (artículo, hilo, informe): el read-back es contra el dataset, no contra el fichero. Un script reabre la tabla de métricas y el texto y comprueba que cada cifra citada existe con el mismo valor, además de las restricciones formales (posts ≤280 caracteres, N gráficos presentes). Una tabla que cuadra y un texto que la contradice es el fallo más caro: el lector se cree el texto.

## Pitfalls

- **Teatro de criterios**: comandos que siempre pasan (`true`, `echo ok`) o que no tocan
  lo que se está cambiando. Si un criterio no puede fallar, no verifica. Ensaya el fallo
  antes de fiarte del verde: corrompe a mano un registro del entregable y comprueba que el
  check se pone rojo — el código de verificación es código y sus propios bugs (un
  desempaquetado equivocado, una ordenación por un campo poco fiable) fabrican verdes falsos.
- **`HTTP 200` es el verde falso más común, y el `size_download` de curl el rojo falso.** Servidores de
  teselas, CDN y APIs protegidas devuelven **200 con cuerpo vacío** (unas teselas exigen API key; el WMTS
  del IGN da 0 bytes sin `Accept`/`Referer`). Al revés también muerde: `curl -o /dev/null -w
  '%{size_download}'` en MSYS reporta **0 con el servidor sirviendo bien** (medido contra
  `raw.githubusercontent.com` y el WMS del IGN). Un criterio de URL cuenta **bytes de verdad**:
  `curl -s "$URL" | wc -c` contra un mínimo, o `grep -q` de una cadena que solo exista si la página cargó;
  para un binario, el magic number (primeros bytes), no el `content-type`. Un criterio que se pone rojo
  con la URL buena cuesta lo mismo que uno verde con la rota, así que el comando se ensaya a mano antes
  de meterlo en el contrato.
- **Un `while x is None: x = descargar()` contra un servicio que responde 200 vacío se cuelga para
  siempre**, sin log ni timeout: el síntoma es un proceso que lleva minutos sin avanzar y la carpeta de
  salida vacía. Todo bucle de reintento lleva tope de intentos y sale con error explícito; un `None` o 0
  bytes es **fallo del intento**, nunca «todavía no ha llegado».
- **Criterio manual sin marcar**: `check` lo deja en ⏳ y no cierra. Si es manual, se marca
  con `marcar <slug> <id> ok` **solo después** de comprobarlo de verdad. Y el manual va
  **sin `::`**: escrito como `:: (manual)` no es manual, se ejecuta como comando y falla
  con un error de shell que enmascara el criterio.
- **Contrato que crece durante la tarea**: se pueden añadir criterios nuevos si aparece un
  riesgo real, pero no se borran los incómodos para poder cerrar.
- **`$var` en un `--criterio` se expande AL CREAR el contrato**: si la verificación usa
  variables de shell (`for f in ...; do grep -q X $f; done`), la shell del `terminal` las
  expande con el entorno del momento y el criterio queda roto silenciosamente (p. ej.
  `grep -q Receta  && ...` sin fichero). Crea los contratos con heredoc de comillas simples
  (`<<'EOF'`) o con rutas literales encadenadas por `&&`.
- **`check` ejecuta los comandos con el cwd del repo del harness, no con el tuyo.** Un contrato creado
  desde el proyecto con comandos relativos (`python scripts/verificar.py`) falla con
  `can't open file '…/MasterMind/scripts/verificar.py'`: el proceso arranca donde vive `harness.py`, no
  donde lanzaste `check`. Escribe el directorio del proyecto explícito en cada criterio
  (`cd "C:/…/proyecto" && python scripts/verificar.py encaje`) y valida con un `check` de prueba antes de
  dar el contrato por bueno. El síntoma delata el fallo: si la ruta del error es la del repo del harness,
  no falta un fichero — falta el `cd`.
- **En el PC Windows los criterios corren con `cmd.exe`, no con bash: nada de `VAR=valor comando`.**
  Un criterio escrito `PYTHONPATH= C:\...\python.exe scripts\verificar.py docs` muere con
  `"PYTHONPATH" no se reconoce como un comando interno o externo` (rc=1) aunque el mismo comando
  funcione en tu terminal MSYS: el prefijo de asignación de entorno es sintaxis POSIX y cmd lo lee
  como nombre de programa. Escribe el criterio en forma cmd —
  `cd /d C:\ruta\proyecto && "C:\...\python.exe" scripts\verificar.py docs` — y valídalo con un
  `check` de prueba. Si el verificador es stdlib puro no necesita variables de entorno: **quitar el
  prefijo es el arreglo más rápido** y el que menos se rompe. Al corregir, edita el campo `verifica`
  del JSON y repite `check`; no conviertas el criterio en manual ni lo borres para poder cerrar.
- **Falso fallo ≠ fallo real**: si un criterio falla, reproduce su comando a mano antes de
  concluir que el trabajo está mal; el bug puede estar en el contrato, no en el entregable.
  Si es el comando el que está roto, arréglalo en el JSON del contrato
  (`~/.mastermind/harness/<slug>.json`, campo `verifica` — `nuevo` no tiene subcomando de
  edición y el propio harness sugiere «edítalo a mano») con una versión probada: no
  conviertas el criterio en manual ni lo borres para poder cerrar.
- **Confundir harness con tests**: el harness fija el listón de ESTA tarea; los tests son
  parte del repo y se quedan. Un criterio puede ser «los tests pasan», no «he escrito tests».
- **Ejecutar comandos de un contrato ajeno**: `plan` primero. Un contrato es un fichero de
  texto; si no es tuyo, no lo ejecutes a ciegas.
- **Olvidar `desactivar`**: una tarea activa bloquea cualquier commit posterior que toque
  otras rutas. Si un commit falla con «fuera de la tarea», es esto.
- **Contrato sin `--ruta`**: se activa y no restringe nada; `nuevo` lo avisa. Si la tarea
  hornea HTML o regenera índices, declarar el glob de salida o el commit se bloquea a mitad.
- **Tests que dependen del estado real**: una suite que lance commits con el hook real debe
  fijar `MM_HARNESS_DIR` a un directorio temporal, o la tarea activa de la sesión la tumba.

## Verificación del propio harness

```bash
python3 -m py_compile scripts/harness.py
MM_HARNESS_DIR=/tmp/h python3 scripts/harness.py nuevo t "probar" --criterio "ok :: true" --criterio "fallo :: false"
MM_HARNESS_DIR=/tmp/h python3 scripts/harness.py check t   # debe salir rc=1
```
