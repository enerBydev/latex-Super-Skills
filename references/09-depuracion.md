---
id: ref-09-depuracion
title: Depuración de LaTeX
sources: [tex-faq, tex-se, chktex, latexmk, latex-project-docs]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# 09 · Depuración

## Método

1. **Primer error, no el último.** Tras el primer `!` los demás suelen ser cascada.
2. `pdflatex -interaction=nonstopmode -halt-on-error -file-line-error doc.tex`
   imprime `archivo:línea: mensaje`.
3. **Bisecar**: comenta la mitad del contenido / paquetes; converge rápido.
4. **MWE**: copia el error a un documento mínimo con `article` y solo los
   paquetes implicados.
5. Clasificar: sintaxis, paquete, fuente, motor, backend (biber), memoria,
   entorno (ruta, versión).
6. Corregir y volver a compilar limpio (`latexmk -C`).

## Anatomía del log

```text
This is pdfTeX, Version 3.141592653-2.6-1.40.25 (TeX Live 2026)
LaTeX2e <2026-06-01> patch level 2
...
! Undefined control sequence.
l.42 \foo
           {bar}
?
```

- `!`: error. `l.42`: línea. La línea siguiente muestra el contexto: lo que
  TeX ya leyó arriba, lo que queda abajo.
- Al final: número de páginas, warnings de overfull/underfull, fuentes
  sustituidas, etiquetas multiplicadas.

## Catálogo de errores

| Mensaje | Causa | Arreglo |
|---|---|---|
| `Undefined control sequence` | comando/paquete ausente o typo | carga el paquete, revisa `\` |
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
| `==> Fatal error occurred` | resumen final | vuelve al primer `!` |

## Warnings que importan

- `Overfull \hbox (12.3pt too wide)`: texto/tabla desborda. Revisa la línea,
  usa `microtype`, `\sloppy`, rediseña la tabla.
- `Underfull \vbox`: espaciado vertical forzado; a menudo inocuo.
- `Hyperref: Token not allowed in a PDF string`: usa `\texorpdfstring`.
- `Label 'x' multiply defined`: etiqueta duplicada.
- `Reference 'x' undefined`: compila dos veces; o la etiqueta no existe.
- `Float too large for page`: reduce la figura.
- `Font Warning: Font shape ... substituted`: el PDF sale con otra fuente.

## Herramientas

```bash
latexmk -C                          # limpiar auxiliares
latexmk -pdf -pvc -interaction=nonstopmode doc.tex
chktex -q doc.tex                   # lint
texcount doc.tex                    # palabras
pdftotext doc.pdf - | head          # ¿texto presente?
pdfinfo doc.pdf                     # páginas, fuentes, metadatos
qpdf --check doc.pdf                # integridad del PDF
```

En el preámbulo: `\listfiles` (versiones), `\errorcontextlines=50` (más
contexto), `draft` (no carga imágenes, acelera).

## Errores de entorno

- Motor equivocado (`fontspec` + pdflatex → Xe/Lua).
- Biber y biblatex desalineados → `tlmgr update --self --all`.
- Ruta con espacios/acentos → comillas y nombres ASCII.
- `.aux` corrupto → limpia y recompila.
- Falta `\end{document}` → “Emergency stop” al final.

## Estrategia con TeX.SE

Busca el mensaje **literal entre comillas** más un contexto (“overfull hbox
table”). Incluye siempre: MWE, log completo, versión (`tex --version`),
motor y lo que ya intentaste.
