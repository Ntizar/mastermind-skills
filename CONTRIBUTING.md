# Contribuir a mastermind-skills

## Qué se acepta

- **Una skill = un procedimiento** que alguien (o un agente) pueda ejecutar y verificar.
  No prompts sueltos, no listas de enlaces, no marketing.
- Mejoras a skills existentes: una trampa medida, un paso que faltaba, un comando que cambió.
- Skills nuevas en castellano o inglés.

## Reglas duras

1. **Sin datos personales ni secretos.** Nada de nombres de personas, rutas de tu máquina,
   tokens, claves, correos ni nombres de proyectos privados. Generaliza los ejemplos.
2. **El contrato de formato** (ver README): frontmatter con `description` ≤60 que arranca
   por «Usar…» / «Use when…», `## Cuándo usar` temprano, `## Pitfalls`, `## Verificación`.
3. **El lint en verde:** `python3 scripts/lint_skills.py skills/` debe salir con código 0.
   La CI lo ejecuta en cada PR; sin verde no se mergea.
4. **Commits convencionales:** `feat(skills): …`, `fix(<skill>): …`, `docs: …`.
5. **Versiona:** si cambias el procedimiento de una skill, sube su `version:` (semver).

## Flujo

```bash
git clone https://github.com/Ntizar/mastermind-skills.git
cd mastermind-skills
# crea o edita skills/<nombre>/SKILL.md (plantilla en plantillas/skill-template.md)
python3 scripts/lint_skills.py skills/
git checkout -b feat/mi-skill
git add skills/<nombre> && git commit -m "feat(skills): <nombre> — <qué aporta>"
git push -u origin feat/mi-skill
# abre la PR; la CI pasa el lint
```

## Criterio de calidad

Una skill buena cuenta lo que **muerde**: las trampas que costaron tiempo, con su medición.
«Verificar que funciona» no es una verificación; «`curl -sI URL` devuelve 200 y el SHA remoto
coincide con `git rev-parse HEAD`» sí lo es.