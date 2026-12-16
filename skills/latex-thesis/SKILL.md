---
name: latex-thesis
description: >
  Tesis y documentos largos: clases book/memoir/KOMA, portada, preliminares,
  capítulos, numeración romana y árabe, bibliografía, figuras, interlineado,
  plantillas oficiales y PDF/A para depósito.
  Use for theses and long documents: book/memoir/KOMA classes, front matter,
  chapters, bibliography, official templates and PDF/A deposit.
version: 0.3.1
requires: [latex-super-skills]
related: [latex-core, latex-bib, latex-paper]
sources: [memoir, koma-script, biblatex, biber, latex-project-docs, texlive-local]
---

# latex-thesis — Tesis y documentos largos

## Cuándo usar

- Tesis, tesina, memoria de máster o trabajo de grado.
- Documento con preliminares, capítulos, apéndices y bibliografía.
- Adaptar una plantilla oficial sin romperla.

## Regla de oro

La plantilla oficial de la universidad manda: úsala y personaliza solo el
preámbulo. Si no hay plantilla, elige `book` (estándar), `memoir` o
`scrbook` (KOMA), no mezcles sus comandos entre sí.

## Esqueleto modular

```latex
\documentclass[12pt,a4paper,twoside]{book}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{microtype}
\usepackage[a4paper,margin=3cm]{geometry}
\usepackage{setspace}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{amsmath}
\usepackage[hidelinks]{hyperref}
\onehalfspacing

\begin{document}
\frontmatter
\maketitle
\tableofcontents
\listoffigures
\listoftables
\mainmatter
\include{capitulos/01-intro}
\include{capitulos/02-metodo}
\appendix
\include{apendices/a-datos}
\backmatter
\printbibliography
\end{document}
```

- `\frontmatter` numera en romanos; `\mainmatter` reinicia en árabes;
  `\backmatter` quita numeración de capítulo.
- `\include` fuerza salto de página y permite compilar capítulos por separado;
  `\input` inserta en el mismo flujo.
- Un archivo `main.tex` + `preamble.tex` + `capitulos/` + `figuras/` + `bib/`
  facilita revisar y versionar.

## Portada y preliminares

- Portada oficial: logos, título, autor, director, departamento, fecha.
- Resumen, palabras clave, declaración de autoría y licencia si la piden.
- Dedicatoria y agradecimientos: van después de la portada.
- Índices: contenido, figuras, tablas, algoritmos, abreviaturas.
- `\addcontentsline{toc}{chapter}{Resumen}` para que aparezcan en el TOC.

## Formato

| Necesitas | Paquete |
|---|---|
| Márgenes exactos | `geometry` |
| Interlineado | `setspace` (`\onehalfspacing`) |
| Encabezados y pies | `fancyhdr` o `scrlayer-scrpage` (KOMA) |
| Estilo de títulos | `titlesec` |
| Estilo del índice | `tocloft` |
| Listas | `enumitem` |
| Espaciado de flotantes | `\setlength{\textfloatsep}{...}` |

- No pelees con la clase: `\newgeometry` cambia márgenes en una página.
- Fija fuentes del reglamento (p. ej. Times): `mathptmx`, `newtx` o
  `fontspec` con XeLaTeX/LuaLaTeX.
- Usa `\cleardoublepage` para páginas de capítulo en `twoside`.

## Bibliografía

```latex
\usepackage[backend=biber,style=apa]{biblatex}
\addbibresource{bib/referencias.bib}
```

- `biblatex` + `biber` (no mezcles con BibTeX): compila
  `pdflatex → biber → pdflatex → pdflatex`.
- Con `latexmk -pdf` todo es automático; sin él, respeta el orden.
- Estilo según norma: `apa`, `ieee`, `authoryear`, `numeric`.
- Depura la biblioteca: claves estables, DOI, sin duplicados.
- Cita mientras escribes; revisa el `.blg` si una entrada no sale.

## PDF/A y depósito

- Repositorios institucionales piden a menudo PDF/A-1b o 2b.
- `pdfx` (pdfLaTeX) o `pdfstandard` en `\DocumentMetadata{...}` + `hyperref`.
- Declarar PDF/A no garantiza conformidad: valida el PDF final con veraPDF.
- `qpdf --check` solo revisa integridad; `pdffonts`/`pdfinfo`, fuentes y
  metadatos.
- Metadatos: título, autor, palabras clave, idioma.
- Genera una copia limpia sin marcas de borrador ni comentarios.

## Defensa

- Reutiliza el material en `latex-beamer` (tema sobrio, handout).
- Lleva el PDF final y una copia con notas del orador.
- Ensaya con la versión `handout` para no depender de los pasos.

## Errores típicos

| Síntoma | Causa probable | Arreglo |
|---|---|---|
| Citas sin resolver | biber no ejecutado | compila en el orden correcto |
| Bibliografía desordenada | mezcla `natbib`/`biblatex` | elige uno |
| Márgenes ignorados | clase fija `geometry` | `\newgeometry` |
| Capítulos en blanco | `\cleardoublepage` en `twoside` | ajusta `openany` |
| Fuente no embebida | fuente Type 1/TrueType | usa `microtype` y fuentes estándar |
| Índice desactualizado | falta pasada | compila dos veces |

## Referencias

- `references/15-tesis.md`: estructura, formato, bibliografía y depósito.
- `references/08-clases-plantillas.md`: clases, KOMA, memoir y revistas.
- `references/06-bibliografia.md`: biblatex, biber y .bib.
- Manual local: `texdoc memoir`, `texdoc scrguide`, `texdoc biblatex`.