---
name: latex-super-skills
description: >
  Router de la Super Skill de LaTeX. Úsalo para cualquier tarea de TeX/LaTeX:
  escribir o depurar documentos, matemáticas, tablas, bibliografía, gráficos,
  tesis, artículos, beamer, fuentes, PDF accesible o elección de paquetes.
  Use for any LaTeX/TeX task: documents, math, tables, bibliography, TikZ,
  thesis, papers, beamer, fonts, accessible PDF, package selection or compile
  errors. Triggers: latex, tex, pdflatex, lualatex, xelatex, tectonic, amsmath,
  tikz, biblatex, tabularray, overleaf, documento, artículo, tesis, plantilla.
version: 0.3.1
domain: router
requires: []
related: [latex-core, latex-math, latex-tables, latex-bib, latex-graphics, latex-debug, latex-beamer, latex-thesis, latex-paper]
sources: [latex-project-docs, ctan, texlive-local, tex-se]
---

# LaTeX Super Skills — Router

Punto de entrada del pack. Solo `latex-super-skills` está registrada e
instalada como skill; los módulos de dominio son archivos dentro de este
paquete. Lee este router primero y después **como máximo dos** módulos.

## Tabla de ruteo

| Señal en la tarea | Leer |
|---|---|
| Estructura de documento, clases, paquetes, errores generales | `latex-core` |
| Ecuaciones, amsmath, alineación, símbolos, unicode-math, unidades | `latex-math` |
| Tablas, booktabs, tabularray, longtable, columnas S | `latex-tables` |
| Citas, biblatex, biber, BibTeX, .bib, JabRef/Zotero | `latex-bib` |
| TikZ, pgfplots, figuras, PSTricks, Asymptote, diagramas | `latex-graphics` |
| Log, errores de compilación, overfull/underfull, fuentes, biber roto | `latex-debug` |
| Presentaciones, diapositivas, beamer, overlays, póster | `latex-beamer` |
| Tesis, tesina, memoria, portada, capítulos, depósito | `latex-thesis` |
| Paper, artículo de revista, envío, revisores, arXiv | `latex-paper` |

Si la tarea cruza dos dominios (p. ej. tabla con unidades → tables + math),
lee dos como máximo y no repitas contenido: cada tema tiene un dueño.

## Protocolo de carga

1. Elige el módulo de la tabla (uno, o dos si la tarea cruza fronteras) y
   léelo con tu herramienta de lectura de archivos en
   `skills/<nombre>/SKILL.md` (p. ej. `skills/latex-thesis/SKILL.md`).
   **No** llames a la herramienta de skills con `latex-core`,
   `latex-thesis` ni ningún otro módulo: no están registrados y fallará.
2. `tools/`, `references/` y `skills/` son relativos al directorio que
   contiene este `SKILL.md` (la raíz de la skill), no al proyecto del
   usuario. Localiza `SKILL.md` si no conoces esa ruta.
3. Con shell disponible, ejecuta desde esa raíz **antes** de leer archivos
   completos: `python3 tools/kb.py search "<tema>" --json`,
   `python3 tools/kb.py get <doc-id> --section "<sección>"` y
   `python3 tools/kb.py cite <doc-id>`.
4. Sin shell (o si el CLI falla), abre `references/INDEX.md` y lee **solo**
   la referencia indicada; para IDs estables (`tex:pkg:...`, `tex:err:...`)
   usa `references/17-glosario.md`.
5. Con MCP: `kb_search`, `kb_get`, `kb_status`, `kb_cite`.
6. Las referencias son una instantánea con fecha (`last_verified`). Si el
   tema puede haber cambiado de versión, contrasta con CTAN,
   https://www.latex-project.org o la documentación local (`texdoc <pkg>`).

## Jerarquía de verdad

1. Documentación local instalada (`texdoc`, `TEXMFDOCDIR`): coincide con tu
   compilador.
2. Sitio oficial del proyecto y manuales en CTAN.
3. Referencias de esta skill.
4. Libros.
5. Respuestas de la comunidad (útiles, pero sujetas a versión).

Si hay conflicto, gana la fuente de mayor jerarquía y anota la versión.

## Reglas anti-alucinación

- No inventes paquetes, opciones ni comandos: si no está en la base, dilo.
- Todo ejemplo debe ser un documento completo y compilable, o un fragmento
  claramente marcado con su entorno.
- Cita la procedencia cuando uses una referencia: documento y sección.
- No mezcles sintaxis de motores sin avisar (pdfLaTeX vs XeLaTeX/LuaLaTeX).
- Distingue “funciona con mi versión” de “documentado”: los logs mandan.

## Chuleta de entorno

```bash
pdflatex -interaction=nonstopmode -halt-on-error doc.tex
latexmk -pdf -pvc doc.tex          # compilación continua
latexmk -xelatex doc.tex           # XeLaTeX
latexmk -lualatex doc.tex          # LuaLaTeX
texdoc amsmath                    # manual local
kpsewhich article.cls             # localizar un archivo
tlmgr info <pkg>                  # metadatos TeX Live
```

## Presupuesto de contexto

- Router ≤ 1500 tokens; módulo de dominio ≤ 1500; referencia ≤ 6000.
- Máximo dos módulos por tarea. No leas referencias “por si acaso”.
