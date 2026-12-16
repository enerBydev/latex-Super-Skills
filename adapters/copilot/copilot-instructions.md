# Copilot instructions — latex-Super-Skills

Para cualquier tarea de LaTeX:

- La skill está en `{{SKILL_ROOT}}`; `tools/`, `references/` y `skills/` se
  resuelven desde ahí.
- Enruta con `{{SKILL_ROOT}}/SKILL.md`; solo `latex-super-skills` está registrada como
  skill. Lee como máximo dos módulos de dominio desde
  `skills/<nombre>/SKILL.md` con la herramienta de archivos, no con la
  herramienta de skills.
- `tools/`, `references/` y `skills/` son relativos al directorio de
  `SKILL.md`, no al proyecto del usuario.
- Usa `references/` como conocimiento de base y `references/INDEX.md` como mapa.
- Con terminal: `python3 tools/kb.py search "<tema>" --json` antes de leer
  referencias completas.
- Cita la fuente (documento y sección) cuando uses una referencia.
- No inventes paquetes, opciones ni comandos: si no está en la base, remite a
  CTAN o latex-project.org.
- Genera documentos completos y compilables.
