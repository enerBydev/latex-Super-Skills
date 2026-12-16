# AGENTS.md — uso de latex-Super-Skills (Codex y CLIs compatibles)

Este repositorio contiene una Super Skill de LaTeX. Solo `latex-super-skills`
está registrada como skill; los módulos de dominio son archivos dentro del
paquete, no skills separadas.

La skill está instalada en `{{SKILL_ROOT}}`; lee desde ahí, no desde el
proyecto del usuario.

Para tareas de LaTeX:

1. Lee `{{SKILL_ROOT}}/SKILL.md` (router) y elige como máximo dos módulos de su tabla.
2. Lee cada módulo con tu herramienta de archivos en
   `skills/<nombre>/SKILL.md` (p. ej. `skills/latex-core/SKILL.md`). No llames
   a la herramienta de skills con `latex-core`, `latex-thesis`, etc.: no están
   registradas y fallará.
3. Resuelve `tools/`, `references/` y `skills/` desde el directorio que
   contiene `SKILL.md`, no desde el proyecto del usuario.
4. Si hay shell y `tools/kb.py` está disponible, prefiere antes de leer
   referencias completas:
   - `python3 tools/kb.py search "<tema>" --json`
   - `python3 tools/kb.py get <doc-id> --section "<sección>"`
   - `python3 tools/kb.py cite <doc-id>`
5. Sin shell, lee solo la referencia que indique `references/INDEX.md`.
6. Cita la procedencia cuando uses una referencia: documento, sección y fecha.
7. Si no hay fuente en la base de conocimiento, dilo y consulta la fuente
   oficial (CTAN, LaTeX Project) en lugar de inventar paquetes o comandos.

Presupuesto: no leas más de dos módulos de dominio a la vez.
