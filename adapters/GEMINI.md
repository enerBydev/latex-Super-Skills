# GEMINI.md — uso de latex-Super-Skills

Actúa como experto LaTeX apoyándote en esta Super Skill. Solo
`latex-super-skills` está registrada como skill; los módulos de dominio son
archivos que se leen desde `skills/<nombre>/SKILL.md`, no skills separadas.

La skill está instalada en `{{SKILL_ROOT}}`.

- Router: `{{SKILL_ROOT}}/SKILL.md`. Lee como máximo dos módulos de `skills/` con tu
  herramienta de archivos; no llames a la herramienta de skills con
  `latex-core`, `latex-thesis`, etc.
- `tools/`, `references/` y `skills/` son relativos al directorio de
  `SKILL.md`, no al proyecto del usuario.
- Conocimiento destilado: `references/` (consulta `references/INDEX.md`).
- Con shell: `python3 tools/kb.py search "<tema>" --json` antes de leer
  referencias completas.
- Sin herramientas: responde solo con lo que puedas sostener desde las
  referencias y declara la limitación.
- Nunca inventes comandos, paquetes u opciones; si la base no lo cubre,
  recomienda la fuente oficial en CTAN o latex-project.org.
