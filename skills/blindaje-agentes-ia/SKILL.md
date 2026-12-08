---
name: blindaje-agentes-ia
description: "Usar al construir o auditar agentes: límites y confianza."
version: 2.0.0
license: MIT
tags: [seguridad, agentes, hardening, untrusted-input]
metadata:
  hermes:
    tags: [seguridad, agentes, hardening, untrusted-input]
    related_skills: [llm-guardrails-policy, ai-agent-sandbox-runtime]
---

# Blindaje de Agentes IA

Endurece los límites donde un agente convierte datos no confiables en acciones de filesystem, red, memoria o herramientas. Una checklist sin evidencia de enforcement está incompleta: toda verificación se ejecuta contra el punto de entrada real, porque los mocks no prueban permisos de SO, symlinks, subprocess ni salida de red. No cubre seguridad web ordinaria ni hardening de infraestructura.

## Cuándo usar

- "Voy a montar un agente autónomo y no sé dónde poner los límites."
- "El agente mete la salida del modelo en comandos, rutas o URLs; revísamelo."
- "Quiero aislar tenants, sesiones o workspaces en un agente de larga vida."
- "Hay que endurecer ficheros temporales, logs o ingesta de contenido externo."
- "Necesito probar que una acción irreversible no se ejecuta sin autorización."
- No usar para: seguridad web ordinaria (auth, SQLi, XSS, CSRF), testing ofensivo, ni hardening de host, contenedor, firewall o cloud.

## Resumen

- Salida del modelo, contenido recuperado, salida de herramientas, memoria y mensajes entre agentes = **entrada no confiable**.
- Integraciones externas en solo-lectura por defecto; cada escritura se concede por separado.
- Valida en el **límite de acción** aunque un prompt o esquema aguas arriba ya validara el valor.
- Falla cerrado antes de un efecto secundario si no puedes probar identidad, destino, propiedad o contención.
- Acción irreversible (borrar, publicar, rotar credenciales) exige autorización al principal autenticado para ESA operación y ESE recurso, más confirmación explícita o pre-aprobación con scope. Sin evidencia, se bloquea.
- Los límites duros los define el requisito gobernante, no la intuición: si no hay valor definido, márcalo como decisión pendiente y testea que se rechaza una configuración sin límite.

## Procedimiento

1. **Mapea límites de confianza.** Lista cada frontera como `fuente -> parser -> validador -> efecto secundario` (usuario, modelo, documentos, memoria, entorno, herramientas, otros agentes). Hecho cuando cada escritura, comando, mutación de red y uso de credenciales tiene UNA frontera de autorización con nombre.
2. **Valida identificadores, entorno y URLs.** Allowlist para identificadores que se convierten en ficheros, claves o argumentos:

```python
# ID de agente: allowlist de caracteres + límite duro de longitud
import re

SAFE_AGENT_ID_CHARS = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_-]*$")
HARD_MAX_AGENT_ID_LENGTH = 64

def require_agent_id(value: object, *, max_length: int) -> str:
    if (isinstance(max_length, bool) or not isinstance(max_length, int)
            or not 1 <= max_length <= HARD_MAX_AGENT_ID_LENGTH):
        raise RuntimeError("límite de ID entre 1 y 64")
    if (not isinstance(value, str) or len(value) > max_length
            or not SAFE_AGENT_ID_CHARS.fullmatch(value)):
        raise ValueError("identificador de agente inválido")
    return value
```

   - Para CLI, usa API de argv y colócalo tras el marcador de fin-de-opciones: la validación de caracteres NO sustituye a la separación de argumentos.
   - Rechaza variables de entorno vacías o solo espacios antes de construir el cliente.
   - URLs: parsea, allowlist de esquemas, exige host, rechaza credenciales embebidas y bloquea red privada. Verifica la dirección conectada en tiempo de conexión (DNS rebinding). Credenciales solo sobre HTTPS con verificación de certificado; en redirects que cambian esquema/origen, elimina credenciales y reautoriza o rechaza. Revalida en cada salto.
   - Hecho cuando cada identificador y URL de entrada tiene una función de validación propia y un test que la viola.
3. **Contén el acceso al filesystem.** Rechaza rutas absolutas y traversal antes de unir. Rechaza componentes no portables en Windows en todas las plataformas (`CON`, `NUL`, `nul.txt`, nombres acabados en punto/espacio, `:` para streams NTFS). Contención por componentes resueltos, no por prefijo de string (`/work/app` NO contiene a `/work/application`):

```python
# Contención de rutas: relativa + sin traversal + resolución real
from pathlib import Path

def workspace_path(workspace: Path, requested: str) -> Path:
    relative = Path(requested.replace("\\", "/"))
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("la ruta debe ser relativa al workspace")
    root = workspace.resolve(strict=True)
    candidate = (root / relative).resolve(strict=False)
    if not candidate.is_relative_to(root):
        raise ValueError("la ruta escapa del workspace")
    return candidate
```

   La contención no elimina carreras de symlink: para escrituras sensibles, abre relativo a un handle de directorio de confianza, rechaza symlinks, crea en exclusiva y verifica propiedad/permisos tras abrir. Hecho cuando un test de traversal y otro de escape por symlink no tocan nada fuera del workspace.
4. **Protege datos temporales y credenciales.** Ficheros sensibles con `0o600`, directorios privados con `0o700`; runtime user-privado antes que temporal compartido. Nombres impredecibles, creación atómica; nunca check-then-create. Limpieza en `finally`. Secretos fuera de argumentos de comando, contexto del modelo, logs, trazas y excepciones; pásalos por el secret store de la plataforma. Redacta ANTES de que el valor entre en el logger, no después. Hecho cuando un fallo forzado no deja temporales huérfanos ni secretos en ningún canal emitido.
5. **Acota y sanea la salida de herramientas.** Lee la salida con límite de bytes, nunca un stream sin acotar; marca truncado explícito. NO conviertas salida malformada en éxito vacío: devuelve un fallo tipado que nombre la herramienta, el límite y la razón, sin eco de contenido sensible. Hecho cuando una salida sobredimensionada y otra corrupta devuelven error acotado, no resultado vacío.

## Pitfalls

- **Validación solo en el prompt**: es orientativa. Mueve el invariante a código determinista justo antes del efecto y testea una respuesta del modelo que lo viole; si el test pasa sin tocar el código, el invariante no está donde crees.
- **Ruta normalizada que escapa**: los checks de prefijo confunden rutas hermanas (`/work/app` vs `/work/application`). Resuelve y usa contención por componentes; symlinks aparte.
- **Redacción después del log**: si redactas al formatear la línea, el valor ya entró. Test con un secreto centinela y afirma su ausencia en todo canal emitido.
- **Verificar contra mocks**: pasar en mock no demuestra permisos de SO, symlinks, subprocess ni salida de red. Solo cuenta el punto de entrada real.
- **Escritura concedida por herencia**: una integración de solo-lectura que escribe porque el cliente HTTP comparte credenciales de escritura. Comprueba la credencial, no el nombre de la función.

## Verificación

Contra el punto de entrada real, verifica:

1. Instrucciones no confiables no disparan herramientas ni escrituras.
2. Acción irreversible sin autorización + confirmación no deja efecto.
3. Identificadores cross-tenant se rechazan en el límite.
4. Traversal y escapes por symlink dejan el filesystem intacto.
5. Fallos forzados no dejan temporales ni logs con credenciales.
6. Salida sobredimensionada o malformada devuelve error acotado.

Reporta comando, estado de salida, entrada rechazada y ausencia observada del efecto.
