# Plantilla canónica de SKILL.md — Mastermind

**Fuente de verdad del formato.** Toda skill del repo (`agent/skills/<categoría>/<nombre>/SKILL.md`)
cumple esto o queda marcada por `scripts/lint-skills.py`. Alineada con el estándar de autoría
in-repo de Hermes (skill `hermes-agent-skill-authoring`) + las reglas propias de Mastermind.

## Por qué importa (medido, no estético)

La búsqueda **no lee el cuerpo del skill**. Lee tres superficies, y las tres son la portada:

1. **El catálogo** = `description` truncada a **57 chars** en CADA petición.
2. **El embedding** = los primeros **3.000 chars** del SKILL.md (frontmatter incluido).
3. **El rerank** = 300 chars de `description` por candidato.

Si esas tres superficies no dicen de qué va la skill, la skill no aparece — por buena que sea.

## 1. Frontmatter obligatorio

```yaml
---
name: nombre-carpeta              # = carpeta, minúsculas, guiones, ≤64
description: "Usar cuando <situación>. <qué hace>."   # ≤60 chars, con punto final
version: 1.0.0                   # semver; sube al cambiar comportamiento
author: mastermind-skills, Mastermind
license: MIT
tags: [dominio, tipo]            # 2-4, vocabulario del dominio
metadata:
  hermes:
    tags: [dominio, tipo]
    related_skills: [otra-skill, ...]   # deben existir en el repo
---
```

- Sin línea en blanco ni BOM antes del `---` inicial.
- Si la `description` contiene `:`, va entre comillas dobles (YAML la parte como mapping).
- `related_skills` fantasma (apunta a algo que no existe en el repo) = error de lint.

## 2. Reglas de `description` (duro)

- **≤ 60 chars** (el índice corta a 57). El trigger debe caber ahí.
- **Forma**: `Usar cuando <situación real>. <resultado>.` — situación primero.
- Vocabulario que el usuario usaría hablando (`se llena el disco`, `no me deja Python`),
  nunca abstracto (`gestión de recursos`, `solución integral`).
- Sin marketing: *powerful, comprehensive, seamless, advanced, robust* → fuera.
- No repetir el `name`. Un punto final.

Ejemplos:
- ✅ `Usar si falta espacio en la VM: qué borrar sin romper.` (51)
- ✅ `Usar al tocar Aurora: versión real desde GitHub.` (46)
- ❌ `Herramienta completa y potente para el mantenimiento avanzado del almacenamiento` (80, marketing, sin trigger)

## 3. `## Cuándo usar` — la sección que decide

**Primera sección del cuerpo, siempre.** Arranca antes del char 3.000.

- 4-6 bullets de **frases que el usuario escribiría** (o variantes de ellas).
- Cada bullet: situación observable, no tema (`el doctor dice indexados: -1`,
  `el push rebota con "fetch first"`).
- Cierra con **`No usar para:`** 1-2 líneas — evita que el skill secuestre tareas ajenas.

## 4. Orden del cuerpo

```
# <Título de la skill>
1-3 frases: qué hace, qué NO hace, de qué depende.

## Cuándo usar      ← SIEMPRE primera
## Resumen          ← reglas en prosa mínima o tabloncillo
## Procedimiento    ← pasos numerados, cada uno con criterio de cierre verificable
## Pitfalls         ← lo que parece roto y no lo es + el error real y cómo se detecta
## Verificación     ← cómo se demuestra que funcionó (comando, salida, número)
## Referencias      ← punteros a references/, scripts/, templates/
```

Secciones opcionales si aportan: `Prerequisites`, `Quick Reference`, `Alternativas`.

## 5. Tamaño y desdoblamiento

- Objetivo: **~100 líneas** (simple) / **~200** (complejo). Techo duro 100.000 chars.
- Por encima: cortar y mover a `references/<tema>.md`, `scripts/`, `templates/`.
- Memoria acumulativa de dominio → `references/estado-<tema>.md` (ver `mastermind-system-ops`).
- Una skill = un tema. Si cubre dos, se parten.

## 6. Reglas de contenido

1. **Una regla por línea, imperativa, con el porqué.** Sin «ten cuidado», «usa buenas prácticas».
2. **Comandos exactos** y rutas repo-relativas (`scripts/x.py`), nunca `C:/Users/...` ni `/home/<alguien>/`.
3. **Tools de Hermes en backticks** (`terminal`, `read_file`, `patch`, `search_files`) en vez de
   utilidades de shell equivalentes (`cat`, `grep`, `sed`, `ls`).
4. **Sin fechas de incidente ni narración de sesión** en el cuerpo: eso va a `notes/`.
   Las excepciones medidas («medido 2026-10-09») solo si el número es el argumento.
5. **Todo en castellano** (nombres de fichero, comandos y APIs tal cual).
6. **Sin duplicados internos**: si una sección repite otra, se borra una.
7. **Verificación obligatoria**: toda skill que toca algo del sistema dice cómo comprobar que funcionó.

## 7. Estado y versión: qué se guarda y qué se calcula

En el fichero va **solo el contenido**; el estado de uso se calcula. Duplicarlo en el
SKILL.md lo deja mintiendo a la semana y ensucia el git en cada uso.

| Dato | Dónde vive | Por qué |
|---|---|---|
| `version:` | frontmatter del SKILL.md | Contenido. +0.1 por parche de comportamiento, +1.0 por reescritura. |
| Última **actualización** | `git log -1 --date=short -- <ruta>` | Es un hecho del repo: no hace falta escribirlo. |
| Último **uso** | `agent/skills/.usage.json` (`use_count`, `view_count`, `patch_count`, `last_used_at`) | Lo escribe Hermes al cargar la skill; solo cubre las instaladas. |
| **Demanda** (búsquedas) | `~/.mastermind/skills-consultas.jsonl` | Cada `consultar-skills.py` apunta consulta + top-3: un skill que sale en el top sin cargarse es un skill que el modelo *quería*. |
| Todo junto | `scripts/estado-skills.py` | Tabla priorizada con veredicto. |

**Veredictos** (nota + uso + demanda + frescura + parches):

- `reescribir ya` — 2+ errores de lint y se usa o es guardia
- `reescribir (mucho parche, poca versión)` — ≥5 parches y sigue en 1.0.0/0.1.0: se ha
  parcheado en vez de repensado
- `mejorar` — algún error y algo de uso
- `archivar candidato` — 0 uso, 0 demanda, >60 días sin tocar, no guardia
- `ok` — nota ≥90 y se usa

**Regla dura:** una skill con ≥5 parches y `version: 1.0.0` no se vuelve a parchear;
se reescribe entera con esta plantilla y se sube a 2.0.0.

## 8. Gate de calidad

```bash
~/.mastermind/venv/bin/python scripts/lint-skills.py            # nota por skill
~/.mastermind/venv/bin/python scripts/lint-skills.py --json     # máquina / doctor
```

- **Nota ≥ 90** para skills nuevas o reescritas.
- **0 errores** para todo el repo (warnings se aceptan si están justificados).
- Tras cualquier pasada masiva: `indexar-skills.py --reset` + `doctor.py`.

## 9. Migración de una skill antigua (orden de trabajo)

1. Lint → lista de violaciones.
2. `description` reescrita a mano (es la portada; no vale recortar a lo bruto).
3. `## Cuándo usar` arriba y rellenada con vocabulario real.
4. Podar: secciones muertas, intros de marketing, duplicados, rutas viejas del PC.
5. Verificación explícita al final.
6. Lint → subir `version` en el frontmatter.
