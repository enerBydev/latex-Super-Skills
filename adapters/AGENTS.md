# AGENTS.md — uso de latex-Super-Skills (Codex y CLIs compatibles)

Este repositorio contiene una Super Skill de LaTeX. Para tareas de LaTeX:

1. Lee `SKILL.md` (router) y elige como máximo dos skills de `skills/`.
2. Carga solo las referencias que el router indique en `references/INDEX.md`.
3. Si hay shell y `tools/kb.py` está disponible, prefiere:
   - `python3 tools/kb.py search "<tema>" --json`
   - `python3 tools/kb.py get <doc-id> --section "<sección>"`
   - `python3 tools/kb.py cite <doc-id>`
4. Cita la procedencia cuando uses una referencia: documento, sección y fecha.
5. Si no hay fuente en la base de conocimiento, dilo y consulta la fuente
   oficial (CTAN, LaTeX Project) en lugar de inventar paquetes o comandos.

Presupuesto: no cargues más de dos skills de dominio a la vez.
