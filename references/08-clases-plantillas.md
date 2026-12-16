---
id: ref-08-clases-plantillas
title: Clases, plantillas, tesis y revistas
sources: [koma-script, memoir, beamer, latex-project-docs, ctan, overleaf-learn]
last_verified: 2026-12-15
license: CC-BY-4.0
---

# 08 · Clases y plantillas

## Taxonomía

| Familia | Ejemplos | Uso |
|---|---|---|
| Estándar | `article`, `report`, `book`, `letter` | base general |
| KOMA-Script | `scrartcl`, `scrreprt`, `scrbook` | diseño europeo flexible |
| memoir | `memoir` | libro/tesis todo-en-uno |
| Presentaciones | `beamer` | diapositivas |
| Revistas | `IEEEtran`, `acmart`, `elsarticle`, `revtex4-2`, `aastex631`, `sn-jnl`, `mnras` | sumisión |
| Tesis | clase de la universidad | requisitos formales |
| CV/cartas | `moderncv`, `europasscv`, `scrlttr2` | documentos cortos |

## article vs report vs book

- `article`: sin capítulos; ideal papers, notas, informes cortos.
- `report`: capítulos + `\part`; informes técnicos y tesis de grado.
- `book`: `\frontmatter` (romanos), `\mainmatter`, `\backmatter`, `\chapter`, `twoside` por defecto.
- `memoir`/KOMA: equivalentes ampliados; elige uno, no mezcles sus comandos con los estándar.

## KOMA-Script

```latex
\documentclass[11pt,a4paper,parskip=half,headings=big]{scrreprt}
\usepackage[automark]{scrlayer-scrpage}
\KOMAoptions{BCOR=10mm, DIV=12}
```

- `DIV` y `BCOR` controlan área de texto y encuadernación.
- `\addtokomafont{disposition}{\rmfamily}` para tipografía de títulos.
- `scrbook` para tesis con capítulos; `scrlttr2` para cartas.
- Documentación: `texdoc scrguide`.
- Con `babel` español, `numbers=noenddot` no basta: añade `es-nosectiondot` (ver 09 · Depuración).

## memoir

```latex
\documentclass[11pt,a4paper,oneside]{memoir}
\chapterstyle{veelo}
\pagestyle{ruled}
\maxtocdepth{subsection}
```

Ofrece capítulos estilizados, `\epigraph`, `\sidebar`, `\verbfile`, y control total de página. Es potente pero invasivo: no cargues paquetes que redefinan lo que memoir ya hace.

## beamer

```latex
\documentclass[aspectratio=169,10pt]{beamer}
\usetheme{Madrid}
\usecolortheme{default}
\title{...}\author{...}\date{\today}

\begin{document}
\frame{\titlepage}
\begin{frame}{Título}
  \begin{itemize}[<+-| alert@+>]
    \item Primero
    \item Segundo
  \end{itemize}
  \begin{block}{Definición}
    Texto
  \end{block}
\end{frame}
\end{document}
```

- `\pause`, `\onslide<>`, `\only<>`, `\uncover<>`, `\alt<>`.
- `columns` con `column{0.5\textwidth}`.
- `handout` para quitar overlays; `notes` para notas del orador.
- No metas `figure` flotante: en beamer usa `center` + `\includegraphics`.
- Temas: `Madrid`, `metropolis` (paquete externo), `CambridgeUS`.

## Tesis

```latex
\documentclass[12pt,a4paper,twoside]{book}
\frontmatter
\maketitle
\input{portada}
\input{dedicatoria}
\input{resumen}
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
```

Checklist: portada oficial, resumen en el idioma exigido, palabras clave,
declaración de autoría, licencia, numeración romana/árabe, márgenes del
reglamento, fuentes embebidas, PDF/A si lo piden.

## Clases de revista

| Revista/editor | Clase | Rasgos |
|---|---|---|
| IEEE | `IEEEtran` | `journal`, `conference`, `\IEEEpeerreviewmaketitle` |
| ACM | `acmart` | `sigconf`, `manuscript`, CCS concepts, teaser |
| Elsevier | `elsarticle` | `preprint`, `\begin{frontmatter}` |
| APS | `revtex4-2` | `aps,prl,twocolumn` |
| AAS | `aastex631` | astronomía |
| Springer | `sn-jnl` | `sn-mathphys`, `sn-basic` |
| MNRAS | `mnras` | astronomía |

No edites la clase de la revista: personaliza tu preámbulo con hooks o paquetes.

## Personalizar sin romper

```latex
\usepackage{geometry}   % márgenes
\usepackage{fancyhdr}   % encabezados
\usepackage{titlesec}   % títulos
\usepackage{tocloft}    % TOC
\usepackage{enumitem}   % listas
\usepackage{setspace}   % interlineado
\usepackage{etoolbox}   % \patchcmd
```

- `\AddToHook{cmd/section/before}{...}` (LaTeX moderno) es más seguro que `\patchcmd`.
- Guarda una copia prístina de la plantilla oficial antes de tocar nada.
- Fija versiones: una plantilla que compila hoy puede romper con un `tlmgr update`.
- Compila con el motor que la plantilla indica (muchas usan `pdflatex`).

## Errores de plantilla

| Síntoma | Causa | Arreglo |
|---|---|---|
| `Command \foo already defined` | dos paquetes | `\providecommand` o desactiva uno |
| Márgenes ignorados | la clase fija geometría | `\newgeometry` o ganchos de la clase |
| `Font ... not found` | fuente propietaria | instala la fuente o usa alternativa |
| Página en blanco extra | `\cleardoublepage` en `twoside` | revisa el modificador |
| Límite de páginas | contenido real | reduce figuras/tablas, `\small`, no trampas |
