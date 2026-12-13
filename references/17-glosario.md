---
id: ref-17-glosario
title: Glosario compartido de TeX/LaTeX
sources: [latex-project-docs, ctan, texlive-local, tex-faq, tex-se]
last_verified: 2026-12-13
license: CC-BY-4.0
---

# 14 · Glosario compartido

Vocabulario de TeX/LaTeX con **IDs estables** para citar términos, paquetes y
errores entre referencias, skills, tests y herramientas sin depender del texto
exacto de una sección.

## Formato de los IDs

`tex:<tipo>:<slug>`

| Tipo | Prefijo | Qué identifica |
|---|---|---|
| Paquete | `tex:pkg:` | paquete, clase o programa del ecosistema |
| Concepto | `tex:concept:` | idea, mecanismo o artefacto de TeX/LaTeX |
| Error | `tex:err:` | mensaje de error o warning del log |

- `slug` en minúsculas ASCII, con palabras separadas por `-`.
- Un ID **no se renombra**: si el término evoluciona se actualiza el texto y se
  conserva el ID; si se retira, se marca como obsoleto.
- Cita el ID entre backticks (`tex:pkg:amsmath`) y enlaza la referencia dueña
  para el detalle.

## Conceptos

| ID | Término | Qué es | Dueño |
|---|---|---|---|
| `tex:concept:token` | Token | Unidad que TeX lee: un carácter con su catcode o una macro ya expandida. | [01](01-nucleo-tex.md) |
| `tex:concept:catcode` | Catcode | Código de categoría (0–15) que decide si un carácter es letra, llave, comentario, espacio, etc. | [01](01-nucleo-tex.md) |
| `tex:concept:macro` | Macro | Comando definido con `\def` o `\newcommand`; TeX lo expande al leerlo. | [01](01-nucleo-tex.md) |
| `tex:concept:group` | Grupo | Ámbito entre llaves o `\begingroup...\endgroup`; al cerrar se deshacen sus cambios. | [01](01-nucleo-tex.md) |
| `tex:concept:box` | Caja | Contenedor de material tipográfico: `\hbox`, `\vbox`, `\vtop`; LaTeX añade `\mbox` y `\parbox`. | [01](01-nucleo-tex.md) |
| `tex:concept:dimen` | Dimensión | Longitud como `12pt` o `0.5\linewidth`, o registro `\dimen`; base del ajuste de cajas. | [01](01-nucleo-tex.md) |
| `tex:concept:glue` | Glue | Longitud elástica (natural, stretch y shrink) que TeX usa para espaciar cajas. | [01](01-nucleo-tex.md) |
| `tex:concept:engine` | Motor | Programa que procesa TeX: pdfTeX, XeTeX o LuaTeX; cambian fuentes, Unicode y salida. | [01](01-nucleo-tex.md) |
| `tex:concept:format` | Formato | Macros precargadas al arrancar el motor (`.fmt`); distingue `tex`, `latex` y `pdflatex`. | [01](01-nucleo-tex.md) |
| `tex:concept:kpathsea` | Kpathsea | Biblioteca de búsqueda de archivos TeX; `kpsewhich` comprueba si un `.sty` está instalado. | [01](01-nucleo-tex.md) |
| `tex:concept:preamble` | Preámbulo | Zona entre `\documentclass` y `\begin{document}`: clases, paquetes y configuración. | [02](02-latex2e.md) |
| `tex:concept:environment` | Entorno | Bloque `\begin{nombre}`/`\end{nombre}` con comportamiento y ámbito propios. | [02](02-latex2e.md) |
| `tex:concept:class` | Clase | Archivo `.cls` que define la estructura del documento (`article`, `book`, `beamer`). | [02](02-latex2e.md) |
| `tex:concept:hook` | Hook | Punto de extensión del kernel moderno (`\AddToHook`) para añadir código sin parchear comandos. | [02](02-latex2e.md) |
| `tex:concept:float` | Flotante | Objeto `figure` o `table` que LaTeX coloca según reglas de página; usa `[htbp]`. | [02](02-latex2e.md) |
| `tex:concept:cross-reference` | Referencia cruzada | `\label` y `\ref`: escriben y leen el `.aux`; necesitan dos pasadas para estabilizarse. | [02](02-latex2e.md) |
| `tex:concept:expl3` | expl3 | Capa de programación LaTeX3 (`\ExplSyntaxOn`, nombres `\__módulo_función`) para paquetes modernos. | [03](03-latex3.md) |
| `tex:concept:math-mode` | Modo matemático | Modo para fórmulas en línea (`$...$`, `\(...\)`) o display (`\[...\]` y entornos). | [04](04-matematicas.md) |
| `tex:concept:aux-file` | Archivo auxiliar | Estado entre pasadas (`.aux`, `.toc`, `.bbl`, `.out`); si se corrompe, se borra y se recompila. | [09](09-depuracion.md) |
| `tex:concept:log` | Log | Archivo `.log` con errores (`!`), warnings (overfull, fuentes) y versiones cargadas. | [09](09-depuracion.md) |
| `tex:concept:mwe` | MWE | Minimal Working Example: documento mínimo completo que reproduce un problema. | [09](09-depuracion.md) |
| `tex:concept:font-encoding` | Codificación de fuente | Mapa de bytes a glifos (`OT1`, `T1`, `TU`); afecta guiones, acentos y símbolos. | [10](10-tipografia-fuentes.md) |
| `tex:concept:pdf-tagging` | Etiquetado PDF | Estructura lógica del PDF (encabezados, tablas, orden de lectura) para accesibilidad. | [11](11-pdf-accesible.md) |
| `tex:concept:shell-escape` | Shell escape | Permiso para ejecutar programas externos al compilar; necesario para `minted` o ciertos gráficos. | [02](02-latex2e.md) |

## Paquetes

| ID | Término | Qué es | Dueño |
|---|---|---|---|
| `tex:pkg:amsmath` | amsmath | Entornos y símbolos matemáticos base (`align`, `cases`, `\text`); casi siempre necesario. | [04](04-matematicas.md) |
| `tex:pkg:amssymb` | amssymb | Símbolos matemáticos de AMS (`\mathbb`, `\mathfrak`); innecesario con `unicode-math`. | [04](04-matematicas.md) |
| `tex:pkg:mathtools` | mathtools | Mejoras sobre amsmath: `\shortintertext`, `\coloneqq`, `dcases` y más. | [04](04-matematicas.md) |
| `tex:pkg:siunitx` | siunitx | Unidades y números con formato consistente (`\qty`, `\num`, columna `S` en tablas). | [04](04-matematicas.md) |
| `tex:pkg:unicode-math` | unicode-math | Matemáticas Unicode con `fontspec`; solo XeLaTeX/LuaLaTeX y sustituye a amssymb. | [04](04-matematicas.md) |
| `tex:pkg:booktabs` | booktabs | Líneas editoriales de tabla (`\toprule`, `\midrule`, `\bottomrule`), sin verticales. | [05](05-tablas.md) |
| `tex:pkg:tabularray` | tabularray | Tablas modernas con `tblr`: estilos por fila y celda, `long` y `talltblr`. | [05](05-tablas.md) |
| `tex:pkg:longtable` | longtable | Tabla de varias páginas que repite cabecera; no es un flotante. | [05](05-tablas.md) |
| `tex:pkg:tabularx` | tabularx | Tabla de ancho fijo con columnas `X` que se ajustan al ancho disponible. | [05](05-tablas.md) |
| `tex:pkg:multirow` | multirow | Celdas que abarcan varias filas, a menudo junto a `\multicolumn`. | [05](05-tablas.md) |
| `tex:pkg:array` | array | Extiende `tabular`: columnas `m` y `b`, `\arraybackslash` y más control de celdas. | [05](05-tablas.md) |
| `tex:pkg:biblatex` | biblatex | Gestión bibliográfica moderna con estilos y citas (`\textcite`, `\printbibliography`). | [06](06-bibliografia.md) |
| `tex:pkg:biber` | biber | Backend de biblatex que procesa el `.bib`; alternativa moderna a BibTeX. | [06](06-bibliografia.md) |
| `tex:pkg:natbib` | natbib | Citas autor-año para BibTeX clásico; habitual en revistas que no aceptan biblatex. | [06](06-bibliografia.md) |
| `tex:pkg:hyperref` | hyperref | Enlaces internos y externos, marcadores y metadatos PDF; cargar casi al final. | [02](02-latex2e.md) |
| `tex:pkg:cleveref` | cleveref | Referencias inteligentes (`\cref`) que incluyen el tipo de objeto; cargar tras hyperref. | [02](02-latex2e.md) |
| `tex:pkg:graphicx` | graphicx | Inclusión de imágenes con `\includegraphics`, `\graphicspath` y transformaciones. | [07](07-graficos.md) |
| `tex:pkg:tikz` | tikz | Lenguaje de dibujo vectorial sobre PGF: nodos, flechas y diagramas. | [07](07-graficos.md) |
| `tex:pkg:pgfplots` | pgfplots | Gráficas de datos sobre TikZ con `axis`, `\addplot` y `compat` fijado. | [07](07-graficos.md) |
| `tex:pkg:geometry` | geometry | Control de márgenes y tamaño de página (`\geometry{margin=2.5cm}`). | [08](08-clases-plantillas.md) |
| `tex:pkg:beamer` | beamer | Clase de presentaciones con diapositivas, bloques y `\pause`. | [08](08-clases-plantillas.md) |
| `tex:pkg:memoir` | memoir | Clase de libro o tesis todo-en-uno con muchas opciones de diseño. | [08](08-clases-plantillas.md) |
| `tex:pkg:enumitem` | enumitem | Control de listas (`\setlist`) para `itemize`, `enumerate` y `description`. | [08](08-clases-plantillas.md) |
| `tex:pkg:fontspec` | fontspec | Selección de fuentes del sistema con XeLaTeX/LuaLaTeX (`\setmainfont`). | [10](10-tipografia-fuentes.md) |
| `tex:pkg:microtype` | microtype | Ajuste fino de espaciado, protrusión y tracking; reduce las cajas overfull. | [10](10-tipografia-fuentes.md) |
| `tex:pkg:babel` | babel | Idiomas, guiones y traducciones con pdfLaTeX; alternativa `polyglossia` en Xe/Lua. | [10](10-tipografia-fuentes.md) |
| `tex:pkg:tagpdf` | tagpdf | Estructuración de PDF etiquetado para accesibilidad; experimental en LaTeX. | [11](11-pdf-accesible.md) |
| `tex:pkg:expl3` | expl3 | Paquete de programación LaTeX3 (`l3kernel`), base de los paquetes modernos. | [03](03-latex3.md) |
| `tex:pkg:l3build` | l3build | Sistema de compilación y test para paquetes LaTeX3. | [03](03-latex3.md) |

## Errores

| ID | Término | Qué es | Dueño |
|---|---|---|---|
| `tex:err:undefined-control-sequence` | Undefined control sequence | Comando no definido o paquete sin cargar; casi siempre es un typo o un `\` de más. | [09](09-depuracion.md) |
| `tex:err:missing-dollar` | Missing $ inserted | `_`, `^` o un comando matemático fuera de modo math; entra con `$...$`. | [09](09-depuracion.md) |
| `tex:err:missing-number` | Missing number | Argumento numérico vacío o mal formado en `\setlength`, opciones o contadores. | [09](09-depuracion.md) |
| `tex:err:illegal-unit` | Illegal unit of measure | Dimensión sin unidad válida (`10` en vez de `10pt`). | [09](09-depuracion.md) |
| `tex:err:file-not-found` | File not found | `.sty`, `.cls` o figura ausente; instala el paquete o corrige la ruta. | [09](09-depuracion.md) |
| `tex:err:missing-begin-document` | Missing \begin{document} | Texto o comando en el preámbulo antes de `\begin{document}`. | [09](09-depuracion.md) |
| `tex:err:runaway-argument` | Runaway argument | Llave sin cerrar; el log suele señalar dónde empezó el argumento. | [09](09-depuracion.md) |
| `tex:err:paragraph-ended` | Paragraph ended before ... | Un argumento se cortó con una línea vacía; cierra la llave. | [09](09-depuracion.md) |
| `tex:err:emergency-stop` | Emergency stop | Error irrecuperable o `\end{document}` perdido; corrige el primer error. | [09](09-depuracion.md) |
| `tex:err:tex-capacity` | TeX capacity exceeded | Límite de TeX excedido (memoria, recursión, input); simplifica el MWE. | [09](09-depuracion.md) |
| `tex:err:extra-brace` | Extra }, or forgotten \endgroup | Grupo o entorno desbalanceado; revisa `{` y `}`. | [09](09-depuracion.md) |
| `tex:err:misplaced-noalign` | Misplaced \noalign | `\hline` o `\toprule` fuera de una fila o justo tras `\\`. | [09](09-depuracion.md) |
| `tex:err:misplaced-omit` | Misplaced \omit | `\multicolumn` mal usado o columna inexistente. | [09](09-depuracion.md) |
| `tex:err:double-superscript` | Double superscript | Doble `^` o `_` (`x^2^3`); agrupa como `x^{2^3}`. | [09](09-depuracion.md) |
| `tex:err:no-line-here-to-end` | There's no line here to end | `\\` al inicio de un párrafo o entre párrafos; elimínalo. | [09](09-depuracion.md) |
| `tex:err:missing-item` | Perhaps a missing \item | Lista mal formada; falta `\item` o cerrar el entorno. | [09](09-depuracion.md) |
| `tex:err:environment-undefined` | Environment undefined | Entorno desconocido: typo en el nombre o paquete sin cargar. | [09](09-depuracion.md) |
| `tex:err:invalid-in-math-mode` | Command invalid in math mode | Comando de texto usado en math; envuélvelo en `\text{...}`. | [09](09-depuracion.md) |
| `tex:err:unicode-not-set-up` | Unicode character not set up | Carácter Unicode sin declarar; usa `\DeclareUnicodeCharacter` o Xe/Lua. | [09](09-depuracion.md) |
| `tex:err:font-shape-undefined` | Font shape undefined | Combinación de familia, serie y forma no disponible; LaTeX sustituye la fuente. | [09](09-depuracion.md) |
| `tex:err:biber-not-found` | biber not found | Biber no instalado o fuera del PATH; instálalo o usa `latexmk`. | [09](09-depuracion.md) |
| `tex:err:biblatex-backend` | biblatex backend | Compilaste con BibTeX un documento configurado con `backend=biber`. | [09](09-depuracion.md) |
| `tex:err:pdftex-image` | pdfTeX error: cannot include image | Imagen no incluible por formato, ruta o motor; convierte a PDF, PNG o JPG. | [09](09-depuracion.md) |
| `tex:err:fatal-error` | Fatal error occurred | Resumen final del log; vuelve al primer `!`. | [09](09-depuracion.md) |
| `tex:err:overfull-hbox` | Overfull \hbox | Warning: material más ancho que la caja; ajusta texto, tabla o `microtype`. | [09](09-depuracion.md) |
| `tex:err:underfull-vbox` | Underfull \vbox | Warning: espacio vertical forzado; a menudo es inocuo. | [09](09-depuracion.md) |
| `tex:err:multiply-defined` | Label multiply defined | Etiqueta duplicada; renombra el `\label`. | [09](09-depuracion.md) |
| `tex:err:undefined-reference` | Reference undefined | `\ref` a una etiqueta inexistente o falta una pasada de compilación. | [09](09-depuracion.md) |
| `tex:err:float-too-large` | Float too large for page | Flotante mayor que la página; reduce el tamaño o usa `[H]` y `\FloatBarrier`. | [09](09-depuracion.md) |

## Fuentes

IDs registrados en `sources/registry.toml`:

| Fuente | Aporta al glosario | Enlace |
|---|---|---|
| `latex-project-docs` | Definiciones del kernel y LaTeX2e | [latex-project.org](https://www.latex-project.org/help/documentation/) |
| `ctan` | Manuales de paquetes y clases | [ctan.org](https://ctan.org) |
| `texlive-local` | Manuales instalados que se consultan con `texdoc` | `texmf://local` |
| `tex-faq` | Errores frecuentes y diagnóstico | [texfaq.org](https://texfaq.org) |
| `tex-se` | Casos prácticos y mensajes reales de usuarios | [tex.stackexchange.com](https://tex.stackexchange.com) |

## Mantenimiento

- Añade un término solo si ninguna referencia existente lo cubre.
- Al cambiar un ID, actualiza sus citas en el repo (`grep -rn 'tex:'`).
- `python3 -m pytest tests/test_glossary.py` valida unicidad, enlaces y
  presupuesto; `latexkb audit` valida manifiesto y procedencia.