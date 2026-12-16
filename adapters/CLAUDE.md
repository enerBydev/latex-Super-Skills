# CLAUDE.md — uso de latex-Super-Skills

Skill registrada: solo `latex-super-skills`. Los módulos de dominio son
archivos del paquete que se leen desde `skills/<nombre>/SKILL.md`; no se cargan
con la herramienta de skills.

La skill está instalada en `{{SKILL_ROOT}}`; resuelve `tools/`, `references/`
y `skills/` desde ahí.

Protocolo:

1. Lee `{{SKILL_ROOT}}/SKILL.md` (router) e identifica la señal de la tarea; selecciona el
   módulo adecuado (máximo dos) de su tabla.
2. Lee el módulo con tu herramienta de archivos, no invoques `latex-core`,
   `latex-thesis` ni otros nombres de dominio como skills.
3. `tools/`, `references/` y `skills/` cuelgan del directorio de `SKILL.md`,
   no del proyecto del usuario.
4. Con shell disponible, usa `python3 tools/kb.py search/get/cite` antes de
   leer referencias completas; sin shell, sigue `references/INDEX.md`.
5. Cada afirmación técnica debe poder rastrearse a una referencia o a una
   fuente oficial; si no, dilo explícitamente.
6. Los ejemplos LaTeX que generes deben compilar: entornos completos,
   paquetes existentes y sintaxis verificada.

No inventes paquetes, opciones ni comandos. Ante duda de versión, consulta
`references/08-clases-plantillas.md` o la documentación del paquete en CTAN.
