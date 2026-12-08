#!/usr/bin/env python3
"""Lint portable de skills (stdlib puro).

Uso: python3 scripts/lint_skills.py [directorio_skills]
Por defecto: skills/ junto a la raíz del repo.

Errores (exit 1): sin frontmatter, sin name/description, description >60,
description sin trigger (Usar/Use when), name != carpeta, sin 'Cuándo usar'
en los primeros 3000 chars, cuerpo >100k chars.
Avisos (no bloquean): sin tags, sin version, sin Pitfalls, sin Verificación.
"""
import re
import sys
from pathlib import Path


def revisar(p: Path):
    errores, avisos = [], []
    txt = p.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", txt, re.S)
    if not m:
        return ["SIN_FRONTMATTER"], []
    fm = m.group(1)
    nombre = re.search(r"(?m)^name:\s*(.+)$", fm)
    desc = re.search(r"(?m)^description:\s*(.+)$", fm)
    if not nombre:
        errores.append("SIN_NAME")
    elif nombre.group(1).strip().strip("\"'") != p.parent.name:
        errores.append("NAME_DISTINTO")
    if not desc:
        errores.append("SIN_DESCRIPTION")
    else:
        d = desc.group(1).strip().strip("\"'")
        if len(d) > 60:
            errores.append(f"DESC_LARGA ({len(d)})")
        if not re.match(r"^(Usar|Usa|Use)\b", d):
            errores.append("DESC_SIN_TRIGGER")
    cuerpo = txt[m.end():]
    if len(cuerpo) > 100_000:
        errores.append("CUERPO_ENORME")
    if not re.search(r"(?m)^## (Cuándo usar|When to Use)", cuerpo[:3000]):
        errores.append("SIN_CUANDO_USAR")
    if not re.search(r"(?m)^tags:", fm):
        avisos.append("SIN_TAGS")
    if not re.search(r"(?m)^version:", fm):
        avisos.append("SIN_VERSION")
    if not re.search(r"(?m)^## (Pitfalls|Trampas)", cuerpo):
        avisos.append("SIN_PITFALLS")
    if not re.search(r"(?m)^## (Verificación|Verification)", cuerpo):
        avisos.append("SIN_VERIFICACION")
    return errores, avisos


def main():
    base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "skills"
    skills = sorted(base.glob("*/SKILL.md"))
    if not skills:
        print(f"Sin skills en {base}")
        return 1
    total_err = 0
    for p in skills:
        errores, avisos = revisar(p)
        estado = "ERROR" if errores else "ok"
        print(f"[{estado}] {p.parent.name}: {', '.join(errores) or '—'}"
              + (f"  (avisos: {', '.join(avisos)})" if avisos else ""))
        total_err += len(errores)
    print(f"\n{len(skills)} skills · {total_err} errores")
    return 1 if total_err else 0


if __name__ == "__main__":
    sys.exit(main())