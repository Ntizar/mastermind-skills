# mastermind-skills

[![Lint](https://github.com/Ntizar/mastermind-skills/actions/workflows/lint.yml/badge.svg)](https://github.com/Ntizar/mastermind-skills/actions/workflows/lint.yml)
[![Licencia](https://img.shields.io/badge/licencia-MIT-green?style=flat-square)](LICENSE)
[![Formato](https://img.shields.io/badge/formato-SKILL.md_verificable-8A2BE2?style=flat-square)](#-el-contrato-de-formato)
[![PRs](https://img.shields.io/badge/PRs-bienvenidas-brightgreen?style=flat-square)](CONTRIBUTING.md)

Biblioteca global de **skills para agentes IA**: procedimientos verificables, no prompts.
Nacieron dentro del sistema Mastermind. Repositorio **privado**: la biblioteca es de uso interno
y del equipo que David invite; se puede compartir skill a skill cuando se decida.

## 📦 Qué hay dentro

| Skill | Para qué sirve |
|---|---|
| `edicion-verificada-de-codigo` | Toda edición de código deja un recibo verificable (diff, test, hash) |
| `harness-criterios` | Fijar criterios de aceptación falsables ANTES de empezar una tarea no trivial |
| `reglas-karpathy` | Cuatro reglas anti-slop para escribir o editar código con agentes |
| `blindaje-agentes-ia` | Límites, permisos y confianza al construir o auditar agentes |
| `gobierno-del-dato` | Un solo dueño por dato: lo que se puede llamar no se copia |
| `consultas-duckdb` | Consultar CSV/JSON/Parquet grandes con DuckDB, con medidas reales |
| `auditoria-coherencia-documental` | Auditar la coherencia numérica de un corpus documental |
| `pdf-optimizacion` | Reducir un PDF para entregarlo por canales con límite de tamaño |

Además: `plantillas/skill-template.md` (el formato), `scripts/lint_skills.py` (el gate) y
CI que lo ejecuta en cada push y PR.

## 💡 Filosofía

```mermaid
flowchart LR
    A["🤖 La IA escribe<br/>programas deterministas"] --> B["⚙️ Los programas<br/>hacen el trabajo"]
    B --> C["✅ El cierre se acredita<br/>SHA · test · URL viva · comando"]
    C -->|"lo aprendido se escribe"| D["📚 skill nueva o mejorada"]
    D --> A
```

- **Sin prueba no hay «listo».** Lo demás es humo.
- **Los criterios se fijan antes de empezar**, no después de ver el resultado.
- **El conocimiento circula en tres capas:** procedimiento (skill), hecho que aplica a todo
  (memoria), historia (nota). Elegir mal la capa es la forma más común de fabricar deuda.

## 🚀 Cómo usar una skill

```mermaid
flowchart LR
    S["📂 skills/&lt;nombre&gt;/"] -->|"copiar"| H["🤖 Hermes<br/>~/.hermes/skills/"]
    S -->|"adaptar el formato"| O["🧩 Otros agentes"]
    T["🏷️ tag o SHA fijo"] -->|"pinear"| E["🏢 Equipos:<br/>versión estable"]
```

1. Copia `skills/<nombre>/` al directorio de skills de tu agente.
   - Hermes Agent: `~/.hermes/skills/<nombre>/`
   - Otros agentes: adapta el formato a su mecanismo de instrucciones/contexto.
2. Cada `SKILL.md` es autocontenido: cuándo usar, procedimiento, trampas (pitfalls) y
   verificación. Los `references/` y `scripts/` adjuntos son parte de la skill.
3. Léela antes de actuar, no después de fallar.

## 📐 El contrato de formato

Toda skill de esta biblioteca cumple:

- Frontmatter YAML: `name` (igual que la carpeta), `description` de **≤60 caracteres** que
  arranca por «Usar…» / «Use when…», `version`, `tags`, `license: MIT`.
- `## Cuándo usar` al principio del cuerpo (el trigger decide si la skill se carga).
- Procedimiento con criterios de hecho («hecho cuando…»).
- `## Pitfalls` con las trampas medidas, y `## Verificación` con la prueba que cierra el trabajo.

El lint (`python3 scripts/lint_skills.py skills/`) comprueba el contrato y bloquea lo que no lo cumple.

## 🔀 Contribuir

```mermaid
flowchart LR
    F["🍴 Fork / clone"] --> E["✏️ Edita o crea<br/>skills/&lt;nombre&gt;/"]
    E --> L["✅ lint local en verde"]
    L --> PR["🔀 Pull Request"]
    PR --> CI["🤖 CI: lint"]
    CI --> M["📦 Merge"]
```

Los colaboradores invitados pueden mejorar una skill existente, añadir una nueva o corregir una trampa.
Reglas en [CONTRIBUTING.md](CONTRIBUTING.md). Resumen: una skill = un procedimiento, sin datos
personales ni secretos, con el lint en verde.

## 🏷️ Versiones fijas para equipos

Una empresa o un equipo puede **pinear** una versión: usa un tag o un SHA de commit concreto
en lugar de `main`. Así una skill «fija» no cambia bajo tus pies hasta que decides actualizar.
Las versiones de cada skill viven en su frontmatter (`version:`).

## 📄 Licencia

MIT — ver [LICENSE](LICENSE). Úsalo, modifícalo, compártelo.