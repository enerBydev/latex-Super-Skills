# AGENTS.md (OpenCode)

Solo `latex-super-skills` está registrada como skill. Los módulos de dominio
son archivos dentro del paquete: léelos en `skills/<nombre>/SKILL.md` con tu
herramienta de archivos (máximo dos) y no los invoques con la herramienta de
skills.

La skill está en `{{SKILL_ROOT}}`. Usa `{{SKILL_ROOT}}/SKILL.md` como router y
`references/INDEX.md` como mapa. `tools/`,
`references/` y `skills/` son relativos al directorio de `SKILL.md`. Con shell:

```bash
python3 tools/kb.py search "beamer overlays" --json
python3 tools/kb.py get beamer --section "overlay"
python3 tools/kb.py cite beamer
```

Reglas: máximo dos módulos leídos, procedencia obligatoria, nada de paquetes
o comandos inventados, y ejemplos completos que compilen.
