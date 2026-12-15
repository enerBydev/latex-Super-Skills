---
id: ref-15-tesis
title: Tesis y documentos largos en LaTeX
sources: [memoir, koma-script, biblatex, biber, latex-project-docs, texlive-local, overleaf-learn]
last_verified: 2026-12-13
license: CC-BY-4.0
---

# 15 · Tesis y documentos largos

## Elección de clase

| Clase | Cuándo usarla |
|---|---|
| `book` | tesis estándar, sin plantilla oficial |
| `report` | informes técnicos y tesis de grado |
| `memoir` | libro/tesis todo-en-uno con diseño fino |
| `scrbook` | KOMA, tipografía europea y opciones claras |
| Clase de la universidad | siempre primero si existe |

- No mezcles comandos de `memoir` o KOMA con los de `book`.
- `twoside` para impresión; `oneside` para lectura digital.
- `openright` (capítulos en impar) o `openany` (sin páginas en blanco).

## Estructura del proyecto

```text
tesis/
├── main.tex
├── preamble.tex
├── capitulos/01-intro.tex …
├── apendices/a-datos.tex
├── figuras/
├── tablas/
└── bib/referencias.bib
```

```latex
\documentclass[12pt,a4paper,twoside,openright]{book}
\input{preamble}
\begin{document}
\frontmatter
\maketitle
\tableofcontents
\mainmatter
\include{capitulos/01-intro}
\appendix
\include{apendices/a-datos}
\backmatter
\printbibliography
\end{document}
```

- `main.tex` solo orquesta; el preámbulo vive aparte.
- `\include` fuerza salto de página y genera `.aux` propios: compila capítulos
  sueltos con `\includeonly{capitulos/02-metodo}`.
- `\input` no fuerza salto y es ideal para fragmentos pequeños.

## Preliminares y numeración

- `\frontmatter`: romanos, sin número en el capítulo.
- `\mainmatter`: reinicia en árabe.
- `\backmatter`: sin numeración de capítulo (bibliografía, anexos).
- Portada oficial: logotipos, título, autor, director, departamento, fecha.
- Resumen, palabras clave, declaración de autoría, licencia.
- `\addcontentsline{toc}{chapter}{Resumen}` para incluir preliminares no
  numerados en el índice.
- `\pagestyle{plain}` en páginas de apertura; `fancyhdr` para el resto.

## Cuerpo y referencias cruzadas

- Un capítulo = un archivo = una idea.
- `\chapter{...}\label{ch:intro}` y `\ref{ch:intro}` / `\autoref`.
- `\cref` de `cleveref` (cargar después de `hyperref`).
- Tablas y figuras en archivos separados si son muchas.
- `\appendix` cambia la numeración a letras.

## Formato

| Necesitas | Paquete |
|---|---|
| Márgenes exactos | `geometry` |
| Interlineado | `setspace` (`\onehalfspacing`) |
| Encabezados | `fancyhdr` o `scrlayer-scrpage` |
| Títulos | `titlesec` |
| Índice | `tocloft` |
| Listas | `enumitem` |
| Figuras junto al texto | `placeins` (`\FloatBarrier`) |
| Espacio entre flotantes | `\setlength{\textfloatsep}{...}` |

- `\newgeometry{margin=2cm}` cambia márgenes en una página concreta.
- Fuentes del reglamento: `mathptmx`/`newtx` (Times), `libertine`,
  `fontspec` con XeLaTeX/LuaLaTeX.
- `microtype` mejora justificación sin cambiar el diseño.
- Evita `\vspace` manuales: ajusta con `\setlength` una sola vez.

## Bibliografía

```latex
\usepackage[backend=biber,style=apa,sorting=nyt]{biblatex}
\addbibresource{bib/referencias.bib}
```

- Orden de compilación: `pdflatex → biber → pdflatex → pdflatex`.
- `latexmk -pdf` automatiza el ciclo; `latexmk -c` limpia auxiliares.
- Estilos: `apa`, `ieee`, `authoryear`, `numeric`, `alphabetic`.
- No mezcles `natbib` y `biblatex` en el mismo documento.
- Revisa el `.blg`: entradas incompletas, campos ignorados, claves repetidas.
- `\nocite{*}` mete toda la biblioteca; útil al principio, peligroso al final.

## Plantillas institucionales

- Guarda una copia prístina antes de tocar nada.
- Personaliza con `\AddToHook` o `\patchcmd` antes que editar el `.cls`.
- Fija versiones: un `tlmgr update` puede romper una plantilla antigua.
- Compila con el motor que indica la plantilla (muchas exigen pdfLaTeX).
- Si la plantilla está en Overleaf, descarga el proyecto completo.

## PDF/A y depósito

- Muchos repositorios piden PDF/A-1b o 2b.
- Genera PDF/A con `pdfx` (pdfLaTeX) o `pdfstandard` en
  `\DocumentMetadata{...}` + `hyperref` (LaTeX moderno).
- Declararlo no garantiza la conformidad: verifica siempre el PDF final.
- Conformidad PDF/A: `verapdf` (veraPDF); en Windows, PAC.
- Integridad del PDF: `qpdf --check doc.pdf` (no valida PDF/A).
- Fuentes embebidas y metadatos: `pdffonts doc.pdf` y `pdfinfo doc.pdf`.
- Revisa transparencias prohibidas e idioma declarado.
- Rellena título, autor, palabras clave y asunto.
- Genera una copia limpia: sin comentarios, marcas de borrador ni `\todo`.

## Defensa

- Deriva las diapositivas a `latex-beamer` (tema sobrio, `handout`).
- Lleva el PDF final, el handout y una copia con notas.
- Ensaya con el modo `handout` para no depender de los pasos.

## Errores típicos

| Síntoma | Causa probable | Arreglo |
|---|---|---|
| Citas sin resolver | biber no ejecutado | compila en orden |
| Bibliografía duplicada | `natbib` + `biblatex` | elige uno |
| Márgenes ignorados | la clase fija `geometry` | `\newgeometry` |
| Capítulos en blanco | `openright` en digital | `openany` |
| Fuente no embebida | fuente propietaria | usa alternativa libre |
| Índice desactualizado | falta pasada | compila dos veces |
| Overfull en tablas | ancho excesivo | `\small`, `tabularx`, `tabularray` |

## Checklist de entrega

- Portada y preliminares según el reglamento.
- Numeración romana/árabe correcta.
- Índices, figuras y tablas actualizados.
- Bibliografía completa y consistente.
- PDF con fuentes embebidas y metadatos.
- Copia de respaldo y repositorio de fuentes.