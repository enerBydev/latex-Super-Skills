# CLAUDE.md — uso de latex-Super-Skills

Skill principal: `SKILL.md` (router). Protocolo:

1. Identifica la señal de la tarea y selecciona la skill de dominio adecuada
   (máximo dos) desde la tabla del router.
2. Carga la referencia concreta, no todo `references/`.
3. Con shell disponible, usa `python3 tools/kb.py search/get/cite` para
   recuperación determinista y procedencia.
4. Cada afirmación técnica debe poder rastrearse a una referencia o a una
   fuente oficial; si no, dilo explícitamente.
5. Los ejemplos LaTeX que generes deben compilar: entornos completos,
   paquetes existentes y sintaxis verificada.

No inventes paquetes, opciones ni comandos. Ante duda de versión, consulta
`references/04-clases-plantillas.md` o la documentación del paquete en CTAN.
