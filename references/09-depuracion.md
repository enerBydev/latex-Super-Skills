---
id: ref-09-depuracion
title: Depuración de LaTeX
sources: [tex-faq, tex-se, chktex, latexmk, latex-project-docs, koma-script]
last_verified: 2026-12-15
license: CC-BY-4.0
---

# 09 · Depuración

## Método

1. **Reproduce** con un comando exacto y guarda el `.log` completo.
2. **Primer error, no el último.** Tras el primer `!` los demás suelen ser
   cascada.
3. **Biseca**: comenta la mitad del contenido o de los paquetes; converge
   rápido.
4. **Minimiza**: copia el error a un MWE con `article` y solo los paquetes
   implicados.
5. **Clasifica**: sintaxis, paquete, fuente, motor, backend (biber), memoria,
   entorno (ruta, versión, permisos).
6. **Corrige y compila limpio**: `latexmk -C` y de nuevo.

```bash
pdflatex -interaction=nonstopmode -halt-on-error -file-line-error doc.tex
latexmk -pdf -interaction=nonstopmode -file-line-error doc.tex
latexmk -C                       # borra auxiliares
latexmk -pdf -pvc doc.tex        # vista previa continua
```

- `-halt-on-error` se detiene en el primer error.
- `-file-line-error` imprime `archivo:línea: mensaje`.
- `-interaction=nonstopmode` no espera entrada, pero sigue tras los errores.
- `-recorder` genera `.fls` con todos los archivos leídos y escritos.
- `-jobname=nombre` y `-output-directory=dir` separan artefactos.

## Anatomía del log

```text
./doc.tex:42: Undefined control sequence.
l.42 \foo
         {bar}
?
```

- La primera línea da archivo y línea si usaste `-file-line-error`.
- `!` marca el error; `l.42` es la línea; el texto siguiente muestra lo
  que TeX ya leyó (arriba) y lo que queda (abajo).
- Al final: páginas, warnings de overfull/underfull, fuentes sustituidas,
  etiquetas multiplicadas y `Output written on ...`.
- `No pages of output` suele indicar que el error ocurrió antes de la
  primera página.
- `Emergency stop` es el resumen de un error irrecuperable anterior:
  vuelve al primer `!`.

## Diagnóstico rápido con TeX

```latex
\listfiles                 % versiones de clases y paquetes en el log
\errorcontextlines=50      % más contexto alrededor del error
\typeout{MARCA: antes de la sección}  % traza de ejecución
\show\foo                  % muestra la definición (pausa en interacción)
\meaning\foo               % imprime la definición como texto
\showhyphens{palabra}      % cortes de guionado posibles
\overfullrule=5pt          % marca visible de overfull
```

Para trazas profundas (¡generan logs enormes!):

```latex
\tracingmacros=1
\tracingcommands=1
\tracingonline=1
% ... código sospechoso ...
\tracingmacros=0
\tracingcommands=0
```

`\tracingall` activa casi todo; úsalo solo en un MWE y desactiva con
`\tracingnone` o volviendo a cero cada contador.

## Catálogo de errores

Cada entrada tiene un ID estable en el [glosario compartido](17-glosario.md#errores)
(por ejemplo, `tex:err:undefined-control-sequence`).

| Mensaje | Causa | Arreglo |
|---|---|---|
| `Undefined control sequence` | comando/paquete ausente o typo | carga el paquete, revisa la barra invertida |
| `Missing $ inserted` | `_`, `^`, `\frac` fuera de math | entra en modo matemático |
| `Missing number, treated as zero` | argumento numérico vacío | revisa `\setlength`, opciones |
| `Illegal unit of measure (pt inserted)` | dimensión mal escrita | `10pt`, `0.5\linewidth` |
| `File 'x.sty' not found` | paquete no instalado | `tlmgr install x` |
| `Missing \begin{document}` | texto en el preámbulo | mueve dentro del documento |
| `Runaway argument?` | llave sin cerrar | balancea `{}` cerca de la línea |
| `Paragraph ended before \foo was complete` | argumento cortado por línea vacía | cierra la llave |
| `Emergency stop` | error irrecuperable previo | corrige el primero |
| `TeX capacity exceeded [input stack size]` | recursión o macro infinita | simplifica, revisa bucles |
| `Extra }, or forgotten \endgroup` | grupo desbalanceado | revisa entornos |
| `Misplaced \noalign` | `\hline`/`\toprule` mal ubicado | inicia la fila correctamente |
| `Misplaced \omit` | `\multicolumn` mal usado | revisa la firma |
| `Double superscript/subscript` | `x^2^3` | `x^{2^3}` |
| `There's no line here to end` | `\\` al inicio o entre párrafos | elimina el `\\` |
| `Something's wrong--perhaps a missing \item` | lista mal formada | `\item` o cierra el entorno |
| `Environment X undefined` | typo o paquete | revisa nombre y carga |
| `Command \foo invalid in math mode` | comando de texto en math | `\text{\foo}` |
| `Unicode character ... not set up` | inputenc/fuente | `\DeclareUnicodeCharacter` o Xe/Lua |
| `Font shape ... undefined (Font) using ... instead` | fuente no disponible | instala la fuente o elige otra |
| `biber: ... not found` | biber ausente | instala biber / `latexmk` |
| `Package biblatex Error: backend` | compilaste con bibtex | usa biber |
| `pdfTeX error: cannot include image` | formato/ruta | convierte o corrige ruta |
| `Option clash for package` | dos opciones distintas | unifica con `\PassOptionsToPackage` |
| `\caption outside float` | pie fuera de flotante | usa `\captionof` o un flotante |
| `Command \foo already defined` | colisión de paquetes | renombra o `\providecommand` |
| `\begin{itemize} ... ended by \end{document}` | entorno sin cerrar | cierra en orden |
| `==> Fatal error occurred` | resumen final | vuelve al primer `!` |

## Warnings que importan

- `Overfull \hbox (12.3pt too wide)`: texto/tabla desborda. Revisa la línea,
  usa `microtype`, `\sloppy`, `\emergencystretch` o rediseña la tabla.
- `Underfull \vbox`: espaciado vertical forzado; a menudo inocuo. Prueba
  `\raggedbottom`.
- `Hyperref: Token not allowed in a PDF string`: usa `\texorpdfstring`.
- `Label 'x' multiply defined`: etiqueta duplicada.
- `Reference 'x' undefined`: compila dos veces; o la etiqueta no existe.
- `Citation 'x' undefined`: falta `\bibliography` o la pasada de biber.
- `There were undefined references`: resumen de referencias/citas.
- `Label(s) may have changed. Rerun`: vuelve a compilar.
- `Float too large for page`: reduce la figura.
- `Font Warning: Font shape ... substituted`: el PDF sale con otra fuente.
- `pdfTeX warning (ext4): destination ... already used`: ancla PDF repetida;
  suele venir de `\tag`, `hyperref` o numeración manual.

Para ver overfull: `\overfullrule=5pt` en el preámbulo. Para relajar el
justificado: `\setlength{\emergencystretch}{3em}` antes de un párrafo difícil.

## Herramientas

```bash
latexmk -C                          # limpiar auxiliares
latexmk -pdf -pvc -interaction=nonstopmode doc.tex
chktex -q doc.tex                   # lint
texcount -inc -sum doc.tex          # palabras
pdftotext -layout doc.pdf - | head  # ¿texto presente?
pdfinfo doc.pdf                     # páginas, fuentes, metadatos
pdffonts doc.pdf                    # fuentes incrustadas
qpdf --check doc.pdf                # integridad del PDF
pdftoppm -png -r 150 doc.pdf pagina  # páginas a imagen
```

En el preámbulo: `\listfiles` (versiones), `\errorcontextlines=50` (más
contexto), `draft` (no carga imágenes, acelera).

## Errores de entorno

- Motor equivocado: `fontspec` o `unicode-math` con pdfLaTeX → XeLaTeX/LuaLaTeX.
- Biber y biblatex desalineados: `tlmgr update --self --all` y revisa
  `biber --version`.
- Ruta con espacios/acentos: comillas y nombres ASCII para `\include` y
  `\includegraphics`.
- `.aux`, `.bbl`, `.bcf` o `.run.xml` corruptos: `latexmk -C` y recompila.
- Falta `\end{document}`: “Emergency stop” al final.
- Paquete actualizado a medias: actualiza todo TeX Live, no solo un paquete.
- Fuentes no encontradas: `fc-cache -f` (XeTeX) o
  `luaotfload-tool --update` (LuaLaTeX).
- `shell escape` desactivado: activa `-shell-escape` solo con código de
  confianza; muchos paquetes no lo necesitan.
- Permisos o disco lleno: revisa `df -h` y el directorio de salida.

## Caso: KOMA-Script + babel español reañade el punto

Síntoma: con `\documentclass[numbers=noenddot]{scrbook}` y
`\usepackage[spanish]{babel}`, los títulos de sección siguen saliendo como
`1.1. Dos`. El TOC puede no mostrar el punto porque `tocbasic`
redefine `\numberline` después de babel.

```latex
\documentclass[numbers=noenddot]{scrbook}
\usepackage[spanish]{babel}   % mal: 1.1. Dos
\begin{document}
\chapter{Uno}
\section{Dos}
\end{document}
```

Causa: el diseño español de babel redefine `\@seccntformat` (y
`\numberline`) al estilo de las clases estándar al inicio del documento:
`\def\@seccntformat#1{\csname the#1\endcsname.\quad}`. Eso pisa el
`\@seccntformat` de KOMA y añade un punto literal que no pasa por
`\autodot`, así que `numbers=noenddot` no lo puede quitar.

Arreglo limpio: desactiva ese diseño con `es-nosectiondot`.

```latex
\usepackage[spanish,es-nosectiondot]{babel}
```

No sirven (verificado con TeX Live 2026): `\KOMAoption{numbers}{noenddot}`
después de babel, `\renewcommand*{\thesection}` ni parchear
`\sectionformat`; el punto no viene de `\autodot` sino de
`\@seccntformat` de babel.

## MWE y estrategia con TeX.SE

```latex
\documentclass{article}
\usepackage{amsmath}    % solo lo implicado
\begin{document}
% mínimo que reproduce el error
\end{document}
```

Incluye siempre: MWE, log completo (o primeras líneas del error), versión
(`tex --version`), motor, sistema y lo que ya intentaste. Busca el mensaje
**literal entre comillas** más contexto (“overfull hbox table”). Evita
capturas de código: pega texto. Si el error depende de una clase de revista,
sustitúyela por `article` o adjunta solo el fragmento relevante.

## Checklist final

- ¿Es el primer error del log?
- ¿Compila el MWE con `article`?
- ¿Cambia al quitar un paquete o al cambiar de motor?
- ¿Quedan warnings de referencias, fuentes u overfull?
- ¿Limpiaste auxiliares antes de la última prueba?
