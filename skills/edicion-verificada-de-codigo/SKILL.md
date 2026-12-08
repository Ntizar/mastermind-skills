---
name: edicion-verificada-de-codigo
description: "Usar al editar código o tests: ¿el cambio se ejecuta?"
version: 1.1.0
author: Mastermind
license: MIT
metadata:
  hermes:
    tags: [edicion, python, tests, verificacion, silent-failure]
    related_skills: [software-development, systematic-debugging, biblia-tests-primero]
---

# Edición verificada — el cambio está en el fichero, pero ¿se ejecuta?

## Cuándo usar

- Cualquier edición de un fichero de código EXISTENTE hecha por búsqueda de texto o índice
  (`patch`, `execute_code`, scripts que reescriben ficheros).
- Añadir métodos o casos de test a una clase que ya existe.
- Un test nuevo «no falla» y sospechas que en realidad no se está ejecutando.

## La pregunta obligatoria

Después de editar no preguntes «¿está en el fichero?» — eso ya lo sabes, lo acabas de escribir.
Pregunta **«¿dónde ha caído y se recoge?»**. Estar y compilar no es ejecutarse.

## Trampa 1 — el bloque cae DENTRO de la función anterior

Al insertar un bloque **con sangría** buscando el texto de la siguiente función/método
(`t.index("def siguiente(")`), si la función previa termina en `return` el bloque queda como una
suite que sigue al `return`: Python lo acepta y **nunca se ejecuta**. Sin error, sin aviso, el fichero
compila y el runner dice OK. Es una de las peores formas de fallar porque no se ve.

- Si el destino es el **final de una clase**, el punto de inserción es el `def` de nivel 0 que le
  sigue; nunca el de una función auxiliar intermedia, que es donde cae por defecto (y en silencio).
- Verifica SIEMPRE la estructura, no la intención:
  `scripts/mapa-estructura.py <fichero> --tests` → lista clases → métodos, avisa del código
  inalcanzable tras un corte (`return`/`raise`) y cuenta los tests recogibles. Stdlib puro.
- Equivalente a mano, si no quieres el script:
  ```python
  import ast
  arbol = ast.parse(open(p, encoding="utf-8").read())
  print({n.name: [m.name for m in n.body if isinstance(m, ast.FunctionDef)]
         for n in arbol.body if isinstance(n, ast.ClassDef)})
  ```
  El bloque tiene que aparecer en la clase/función que esperas.

### Trampa 1b — el cierre que encuentras no es el del bloque que crees (JS/HTML)

El equivalente en un `<script>` grande, y el que más veces se repite. Para insertar «después de crear
el mapa» se busca el primer cierre desde su inicio:

```python
ini = s.index('const mapa = L.map("mapa", {')     # empieza bien
j   = s.index('});', ini)                         # ...y este '});' NO es el del mapa
```

Ese `});` cierra el primer callback de dentro de las opciones, así que el bloque nuevo aterriza
**dentro de otra función**, que se ejecuta solo al abrir una ficha. El fichero compila, el parche
dice «éxito», y en el arranque no pasa nada: la escala del mapa simplemente no existía.

- **Anclar en una línea única cuyo nivel conozcas**, no en el primer delimitador que aparezca: la
  línea siguiente a la que sí es tuya, o el marcador que va justo después del bloque.
- **Si el código tiene que correr al arrancar, la prueba es que corra**: buscar el efecto en el DOM
  (`document.querySelector('.leaflet-control-scale')`) o el símbolo en `window`. Que la inserción
  devuelva éxito no dice nada del nivel al que cayó.
- `node --check` tampoco lo ve: el bloque es sintácticamente válido donde cayó. Solo se nota
  ejecutando.

**La regla que cubre las tres variantes** —regex `.*?` que se come entradas de al lado, `rfind` de un
identificador que también aparece como uso, e inserción en el cierre equivocado—: **ninguna edición
por patrón de texto es segura si no puedes decir cuántas veces aparece el patrón y qué hay a su
alrededor.** Antes: `grep -c` del ancla y leer su contexto. Después: contar lo que debe quedar
(`len(re.findall(r'id:"', bloque))`) y comparar con lo esperado. Y en ficheros grandes, cortar por
número de línea leído de un `grep -n`, no por `index()`/`rfind()`.

## Trampa 2 — un test que no se recoge no falla: no cuenta

El recuento del runner es la prueba de que se recogieron. Si añadiste 4 casos y sigue diciendo
`Ran 32 tests`, no se están ejecutando (trampa 1), o el fichero que editaste no es el que corre.
Cuadra el número antes de creerte ningún OK.

## Trampa 3 — el fixture compartido contamina a los demás casos

Si varios casos escriben en el MISMO sitio (una `HOME` de mentira, un directorio de datos), los que
corren antes dejan residuo y rompen el que asume «estado vacío» (`2 != 0`), además de forma
dependiente del orden alfabético: el fallo aparece y desaparece según qué casos añadas.

- Limpia el estado en `setUp()`, no en el primer test:
  `shutil.rmtree(<dir compartido>, ignore_errors=True)` y luego crea lo que haga falta.
- Un fallo que depende del orden de ejecución es del andamiaje, no del código: arréglalo ahí, no
  reordenando casos ni aflojando el assert.
- No afirmes el orden de una colección que no es contrato: `assertEqual(sorted(x), [...])`. Si el orden
  importa de verdad, que el contrato lo diga; si no, ordenar en el assert evita fallos que no significan
  nada.

## Trampa 4 — el runner lanza un intérprete de OTRA máquina

Un test que hace `subprocess.run(["C:/Users/.../python.exe", ...])` o cualquier ruta literal
de host no está ejecutando el código bajo prueba: en el otro host el proceso ni arranca, la
excepción cae en el `except` del caso y el informe dice «0%» o «todos fallan». El runner
funcionó; lo que no corrió fue el test. Deriva el intérprete del dueño de las constantes
(`constantes.VENV`) o de `sys.executable`, nunca de una ruta de una máquina concreta.

El mismo fallo al revés: un script de `tools/` o un criterio que se lanza con el `python3` del
sistema en un repo cuyas dependencias viven en `.venv` muere con `ModuleNotFoundError` y el rojo
es del arnés. O el comando usa `.venv/bin/python`, o el script se re-ejecuta solo al arrancar:

```python
import os, sys
try:
    import flask  # la dependencia que delata el intérprete equivocado
except ImportError:
    venv = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        ".venv", "bin", "python")
    if os.path.exists(venv) and os.path.realpath(sys.executable) != os.path.realpath(venv):
        os.execv(venv, [venv] + sys.argv)
    raise
```

## Trampa 5 — el artefacto generado se commitea y la CI lo regenera

Si el repo versiona salidas de generador (`audit/`, `components.json`, `LLM.md`, un catálogo
HTML), cambiar la fuente y no regenerarlas deja el árbol verde en local pero la CI en rojo:
el paso de sincronía regenera y compara. El lint del código no lo ve porque el código es
correcto; lo que está viejo es la salida.

- Tras tocar la fuente, ejecuta **el mismo generador que ejecuta la CI** y commitea su salida
  en el mismo push.
- Si el generador incluye conteos, el diff es la señal: un informe con números de reglas viejos
  es un fallo de entrega, no ruido.
- No edites la salida a mano para «cuadrarla»: la siguiente regeneración la pisa y la auditoría
  lo caza.

## Trampa 6 — dos `var` con el mismo nombre en el mismo ámbito

En un JS grande (un IIFE de miles de líneas) es fácil añadir `var LISTA = []` cuando ya existía
`var LISTA = {}` para otra cosa. No hay error: `var` redeclara y **la segunda asignación borra la
primera**; el flujo viejo empieza a leer un array donde esperaba un objeto y pierde su estado en
silencio.

- Antes de declarar una global nueva: `grep -n "var NOMBRE" fichero.js` y elige un nombre libre.
- Añade un test estático que cuente la declaración: `assertEqual(js.count("var NOMBRE"), 1)`.
- Si dos estructuras conviven a propósito, nombres distintos (`HIST_DIRECTO` vs `CONV_LISTA`),
  nunca el mismo con otra forma.

## Trampa 7 — el fixture sustituye la función que el test quiere probar

Una clase base de tests suele neutralizar colaboradores para aislar: `modulo.al_guardar_turno =
lambda *a, **k: None`, `modulo.ssh = lambda *a: {"ok": True}`. Si el caso nuevo prueba justo ese
colaborador, el test pasa sin ejecutar nada: la función real nunca se llama y el assert no ve
ningún efecto. No hay error, hay un falso verde.

- Si el caso prueba el colaborador, **restaura el original** en su `setUp`
  (`conv.al_guardar_turno = self._orig["conv_al_guardar"]`) y deja que el `tearDown` lo reponga.
- Comprueba que el test **falla si quitas la llamada** (o el efecto): un caso que sigue verde con
  el código roto no está midiendo nada.
- El mock del colaborador es para los casos que NO lo prueban; no lo dejes puesto en la base sin
  una vía de escape.

## Trampa 8 — `%` de shell contra `%` de Python

Los comandos que devuelven metadatos llevan `%` literal: `find -printf '%s\t%p\n'`, `stat -c
'%s %Y %A'`, `date +%s`. Meterlos en una cadena formateada con `%` lanza `ValueError:
unsupported format character` o, si el `%` coincide con un especificador, **se come el formato** y
el comando sale mal sin que el parser proteste.

- Concatena el comando (`"stat -c '%s' " + shq(ruta)`) o usa f-string, que no interpreta `%`.
- Si usas `str.format`, escapa las llaves y deja los `%` intactos.
- Prohibido `"stat -c '%s' %s" % (ruta,)`: el primer `%s` es del comando y el segundo de Python;
  es el mismo símbolo con dos dueños.

## Trampa 9 — el mock de shell valida el parser, no el comando

Un `ssh`/`subprocess` simulado devuelve la salida que tú escribiste aunque el comando esté mal
formado, mal citado o con un `%` roto: el parser acierta y el comando real falla en el VM. El mock
prueba la lógica de parseo; no prueba el shell.

- Ejecuta el comando **al menos una vez de verdad**, con el mismo runner en local
  (`bash -lc`, mismas comillas, mismos argumentos) antes de darlo por bueno.
- Para pruebas destructivas, usa un directorio de `/tmp` y restaura/limpia al acabar.
- Un ciclo completo real (listar → crear → renombrar → borrar → restaurar) vale más que veinte
  asserts contra una salida inventada.

## Trampa 10 — el test busca un `id` que el rediseño borró

Al unificar dos listas o mover un bloque a `<details>`, los tests que hacen
`assertIn('id="lista-vieja"', html)` se ponen rojos aunque el comportamiento sea correcto: no
están probando la función, están fijando el marcado. Borrar el assert o relajarlo a `assertTrue`
es peor: pierdes el contrato.

- Actualiza el selector al **nuevo contrato** en el mismo commit (`data-conv-lista="1"`,
  `data-panel="archivos"`), no al `id` que ya no existe.
- Prefiere `data-*` estables para los tests de estructura: sobreviven a cambios de presentación.
- Si el rediseño elimina una feature de verdad, el test debe cambiar de intención (probar la
  nueva), no desaparecer sin más.

## Trampa 11 — el helper nuevo no está en `__all__`

Si un módulo se consume con `from backend.auth import *`, una función recién añadida **no existe** en el
importador hasta que figure en `__all__`. `compileall` no lo ve (es un error de ejecución), los tests que
monkeypatchean el módulo directamente tampoco, y el fallo aparece solo en el camino real:
`NameError: name 'vm_escribir_atomico' is not defined` en mitad de «crear sesión».

- Al añadir cualquier función que se use desde otro módulo, añádela también a `__all__` en el mismo commit.
- Mejor aún: importa por nombre (`from backend.auth import vm_escribir_atomico`), que falla al importar y no
  en producción.
- Si el test mockea el módulo entero, añade un caso que **llame al camino real** (crear la pestaña, guardar el
  turno) para que el `NameError` salga en la suite.

## Trampa 12 — la variante nueva deja huérfanos los mocks del nombre viejo

Al introducir una variante de una función (`sesiones_guardar` → `sesiones_guardar_rapido`), los tests que
hacen `parche("sesiones_guardar", ...)` o cuentan llamadas al nombre viejo siguen verdes contra una ruta
que ya no se ejecuta: el mock no se llama, el assert de efecto no ve nada y el fallo aparece en producción.

- Busca en el mismo commit todos los `parche("...")`, `mock.patch` y `assert_called` del nombre viejo y
  actualízalos a la variante.
- Añade un caso que recorra el camino nuevo de punta a punta; el mock del nombre viejo no lo cubre.
- Si la variante solo cambia el transporte (local + VM en segundo plano), el test debe medir el contrato
  nuevo: responde sin esperar al VM y el estado local ya contiene el cambio.

## Trampa 13 — el assert de ausencia casa con el comentario

`assertNotIn("window.prompt", bloque)` falla si el código nuevo lleva un comentario que explica «fuera
`window.prompt`»: el test mide el texto, no la llamada. Pasa igual con `eval`, `innerHTML` o cualquier
identificador que la documentación mencione.

- Busca la forma invocable (`"window.prompt("`, `"innerHTML ="`) o el AST, no el identificador suelto.
- Mejor aún: afirma la conducta (no se abre diálogo, la sesión se crea) en vez de la cadena.

## Trampa 14 — un 500 HTML se disfraza de SyntaxError en el cliente

Flask devuelve HTML en sus páginas de error (500, 404, redirección a login). Un
`fetch(...).then(r => r.json())` en Safari lanza `SyntaxError: The string did not match the
expected pattern`; el usuario ve un error de parseo y tú pierdes la causa real (un `NameError`
en la ruta, una sesión caducada, un 504 del proxy).

- Prueba el **endpoint completo** con `app.test_client()` y auth simulada, no solo la función pura:
  un import que falta o un `NameError` solo aparece al recorrer la ruta. Afirma
  `status_code == 200` y `get_json()`.
- Registra un `errorhandler(Exception)` que devuelva JSON para `request.path.startswith("/api/")`,
  incluidas las `HTTPException`; un fallo interno nunca debe llegar al cliente como HTML.
- En el frontend, lee `text()` y parsea con control; detecta `r.redirected` (sesión caducada) y
  `Content-Type: text/html` antes de intentar JSON. Muestra el HTTP y un fragmento legible, no el
  `SyntaxError`.
- Si el cliente conserva una vista cacheada, úsala cuando la petición falle: una lista en blanco
  por un 500 es peor que una lista vieja con un aviso.

## Trampa 15 — el script por lotes murió a mitad: estado parcial ≠ corrupción

Un generador que recorre cientos de ficheros puede agotar el timeout del terminal a mitad del bucle: algunas salidas ya escritas, otras no, y el error de timeout no dice nada del estado real. No diagnostiques «a mitad» como corrupción ni re-empieces desde cero por miedo:

- Primero comprueba si el script es idempotente (o tiene dry-run): si cada fichero ya procesado sale como «ya-ok» en la siguiente pasada, re-lanzar es seguro y completa solo lo que falta.
- Re-lanza con timeout mayor en vez de trocear el bucle a mano; el resumen por estados («ya-ok / actualizada / insertada») es el diff exacto de lo que quedó pendiente.
- Si NO es idempotente, no re-lances a ciegas: mira qué ficheros quedaron escritos (`git status`/`git diff`) y devuelve el árbol a un estado limpio antes de repetir.

## Trampa 16 — el nombre parcheado no existe en el árbol vigente

Al arreglar una variable «mal nombrada», parchear desde el recuerdo de TU copia local
introduce un `NameError` si el árbol vigente (tras un pull/rebase o el trabajo de otro
host) usa otro nombre en ese bloque. Ni `py_compile` ni `node --check` lo cazan: validan
sintaxis, no referencias; el fichero compila «bien» y explota solo al ejecutar esa rama.

- Antes de renombrar, confirma que el nombre EXISTE y dónde se asigna:
  `grep -n "nombre" fichero` y lee el bloque. El nombre correcto de una variable es el
  que asigna el resultado justo encima de su uso, no el que tú recuerdas.
- Tras una fusión, verifica contra el árbol POST-fusión y re-ejecuta los tests antes de
  continuar: verde del arnés = la fusión no rompió nada (la regla de re-ejecutar tras
  resolver conflicto vive en el skill `github-workflow`).

## Trampa 17 — al añadir una entrada al final de un literal, el parche se come el cierre

Para añadir un elemento nuevo (una rama de `dict`, un caso de `list`) lo natural es anclar en
la última línea del literal y «sustituirla» por sí misma más la entrada nueva. Si el
`old_string` termina en el cierre (`),`, `}`, `],`), ese cierre **desaparece** del fichero: el
parche informa de éxito, el fichero queda con un `SyntaxError` en la línea siguiente y el
error solo aparece cuando alguien importa el módulo.

- Ancla en el **contenido** de la última entrada (sin su coma ni su paréntesis) y vuelve a
escribir el cierre completo en el `new_string`. Si el parche devuelve un `SyntaxError` en el
lint, es esto: relee el bloque y repón la línea de cierre antes de tocar nada más.
- Tras cualquier edición de una estructura literal, `python -c "import ast,pathlib;
  ast.parse(pathlib.Path('f').read_text(encoding='utf-8'))"` (o el lint del editor) ANTES de
ejecutar: el fichero se «escribió bien» y aun así no se puede importar.
- Es el mismo patrón cuando se duplica una clave: si el `new_string` repite una asignación que
  ya estaba dos líneas más arriba, el resultado compila pero crea dos objetos y el primero se
  perder (o consume el doble de memoria). Verifica el bloque completo, no solo que el texto
  nuevo aparezca.
- **Variante: el bloque insertado trae su propio cierre.** Pegar dentro de un `dict`/`list` un
  fragmento que termina en `}` o `]` **cierra el literal ahí**: las entradas posteriores quedan
  fuera, como sentencias de módulo, y el error aparece al ejecutar, no al compilar. Añade las
  entradas nuevas DESPUÉS del cierre del literal, nunca antes con un cierre propio, y verifica
  la estructura además de la sintaxis: las claves reales se listan con `ast`
  (`[k.value for k in nodo.value.keys]`) o con `scripts/mapa-estructura.py`, porque un
  `ast.parse` en verde no distingue un dict de 20 claves de uno de 15 más 5 tuplas sueltas.

## Trampa 18 — la ruta guardada pierde la caja y en Windows no se nota

`Path.rglob("esquema.md")` en Windows devuelve la ruta con la **caja del patrón**, no la del
fichero real (`ESQUEMA.md`). Si esa ruta se guarda en un artefacto versionado (un índice, un
manifiesto, una tabla de rutas) y el diccionario que deduplica va con clave en minúsculas, la
pasada en minúsculas **sobrescribe la buena**: el artefacto declara cientos de rutas que en Linux
no existen, y el check de existencia — `Path(p).exists()`, case-insensitive en Windows — las da
por buenas. Verde en el PC, roto en la VM.

- Guarda siempre el nombre **real** del fichero, no el que devolvió el glob con patrón:
  `p.with_name(next((h.name for h in p.parent.iterdir() if h.name.lower() == "esquema.md"), p.name))`,
  o `rglob("*")` filtrando por `.name.lower()`.
- Verifica la caja **case-sensitive**: comparar `pathlib.Path(p).name == "ESQUEMA.md"` sobre todas
  las entradas, o `git ls-files` (git guarda la caja real). `exists()` no prueba nada sobre la caja.
- Un `rglob` por patrón en minúsculas sirve para **encontrar** el fichero en cualquiera de las dos
  cajas; nunca para **escribir** su ruta.

## Verificar el JS de una página sin navegador

Cuando la página es HTML + JS estático (un explorador que carga un JSON, un catálogo, un
dashboard sin framework) y no hay navegador disponible, no te quedes en `node --check`:
`node --check` solo mira sintaxis, no que la página se monte.

1. Instala `linkedom` en un directorio de scratch, **no en el repo**.
2. Carga el HTML y define `window`, `document`, `localStorage` y `fetch` (devuelve el JSON
   real desde disco); si el código consulta `matchMedia`, devuelve `{ matches: false }`.
3. Espera la carga asíncrona (`await new Promise(r => setTimeout(r, 0))`) antes de afirmar.
4. Afirma sobre el DOM renderizado: número de tarjetas, resultado de una búsqueda, filtro
   aplicado, ficha con `h2` y bloque de código. Eso es lo que ve el usuario.
5. El total esperado se **calcula** de los datos, no se escribe a mano: si el JSON crece y el
   test dice `655 != 653`, el fallo es del test. Un número fijo convierte cada alta de dato en
   un falso rojo.

`linkedom` no implementa `scrollIntoView` ni `matchMedia`: si el código los llama sin
guarda, el test falla por el entorno, no por la lógica. Añade la guarda
(`if (el.scrollIntoView && ...)`) porque en un navegador real también puede faltar. No
sustituye la mirada visual: sirve para cazar lógica (totales, selector de ficha, estado
vacío) que el lint y la sintaxis no ven.

Si el proyecto ya tiene un renderizador de su plantilla (`render_index_prueba.py` o similar),
úsalo en vez de montar el HTML a mano: así se prueban los `id`, los `data-*` y el orden real de
los `<script>`. Inyecta los datos con un `fetch` simulado que devuelva el JSON real de disco.
Cuando el código use `closest`, `CustomEvent` o `<details>`, `jsdom` con
`{ runScripts: "dangerously", url: "http://localhost" }` aguanta mejor que `linkedom`.

No te quedes en contar filas: recorre el flujo que duele. Abre una fila huérfana y comprueba que
pinta su historial; pulsa renombrar/archivar y comprueba el cuerpo del POST; abre el otro tipo de
contenido (un modelo directo, una pestaña) y comprueba que no se ha mezclado. Un contador verde
Un contador verde con el 90% del flujo muerto no es una verificación.

## Verificar la página CON navegador real (mock JSON + servidor local)

Cuando hay navegador disponible (browser_exec en escritorio), la prueba en navegador real es el mejor receipt para una página HTML+JS: mismo montaje que la sección anterior pero entorno real, y caza lo que un DOM simulado no ve. La disciplina es la misma:

1. **Sirve la página por http, nunca file://**: los `fetch()` a datos se bloquean en file://. Servidor efímero con auto-apagado para no dejar procesos zombis: un `TCPServer` propio con `threading.Timer(300, srv.shutdown).start()` en background. Pitfall: con `python -c "…"` los flags que van tras el código no los lee el servidor (caen en `sys.argv`) — un `SimpleHTTPRequestHandler` instanciado a mano sirve el CWD; arranca en el workdir correcto o usa `python -m http.server PUERTO --directory REPO`, que sí procesa `--directory`.
2. **Mock JSON con números diseñados**: elige valores para que cada columna o categoría sea distinguible de las demás (nada de todo unos y ceros) y afirma los valores EXACTOS que pinta el DOM, incluido el formato (separador de miles, coma decimal, símbolo %): el formateo es parte del contrato que ve el usuario.
3. **Punto de inyección sin tocar el repo**: si la página acepta el fichero de datos por parámetro (`?datos=mock.json`), apúntalo al mock; borra el mock del árbol antes de commitear.
4. **Extrae y afirma sobre el DOM renderizado** (filas de tabla, texto de celdas, badges de estado), no sobre variables JS: es lo único que prueba que el flujo entero (fetch → parse → render) se ejecutó.

## Verificar el despliegue push=deploy

En los repos estáticos que despliegan al pushear (`push main = live`), la verificación no acaba en
el smoke local: el push ES el deploy, así que la prueba final es el sitio vivo.

1. Escalera antes de pushear: smoke local en navegador (file:// vale si la página degrada sin sus
   datos; si pide fetch a ficheros locales, sirve por http como arriba) y `node --check` del
   `<script>` extraído del HTML.
2. Tras el push, el deploy se vigila con `gh run list --repo <owner>/<repo> --limit 1`, NO con
   `gh api .../pages/builds/latest`: con `build_type: workflow` ese endpoint responde 404.
3. Receipt del HTML vivo: `curl "https://dominio/?v=$(date +%s)"` con grep de marcadores NUEVOS y
   ausencia de los viejos (el `?v=` salta cachés intermedias). Si tu caché DNS local apunta al host
   viejo, `curl --resolve dominio:80:IP_DEL_NUEVO_HOST` te da lo que servirá el mundo sin esperarla.
4. No exportes `GH_TOKEN`/`GITHUB_TOKEN` de un .env ajeno encima de la sesión de gh: pisas sus
   credenciales válidas y todo `gh api` devuelve 401. Si gh ya está autenticado, no lo pises.

## Verificar la entrega versionada

Si el cambio termina en una release con tag, el orden tag → validador → push y el caso del
tag ya creado están en `references/release-con-tag.md`.

## Checklist antes de dar un cambio por bueno

1. Estructura verificada con `ast` (o el script): el bloque está donde esperas y no hay código tras un `return`.
2. El recuento de tests cuadra con lo que añadiste.
3. El caso nuevo falla si rompes el código a propósito (una vez, a mano): eso es lo único que prueba que se ejecuta.
4. Ningún caso cambia de resultado por quién corra antes → fixtures limpias en `setUp()`.
5. El runner usa el intérprete del proyecto (`constantes.VENV` o `sys.executable`), no una ruta de otra máquina: si no, el 0% es del arnés, no del código.
6. El comando de shell se ejecutó **de verdad** al menos una vez con el runner real: el mock valida el parser, no el quoting ni los `%`.
