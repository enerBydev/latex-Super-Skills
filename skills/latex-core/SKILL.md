---
name: latex-core
description: >
  Fundamentos de LaTeX: estructura de documento, clases, paquetes, opciones,
  entornos, contadores, flotantes, referencias cruzadas, hipervínculos y
  organización de un proyecto. Úsala para empezar un documento, elegir clase,
  arreglar la estructura o entender el núcleo de LaTeX2e.
  Use for LaTeX document structure, classes, packages, counters, floats,
  cross-references, hyperref and project layout.
version: 0.1.0
requires: [latex-super-skills]
related: [latex-debug, latex-tables]
sources: [latex-project-docs, latex2e-help-texinfo, texlive-local, koma-script, memoir]
---

# latex-core — Fundamentos y estructura

## Cuándo usar

- Empezar un documento, artículo, informe o tesis.
- Elegir clase (`article`, `report`, `book`, `memoir`, KOMA, `beamer`).
- Ordenar el preámbulo, cargar paquetes y resolver conflictos básicos.
- Referencias cruzadas, índice, hipervínculos, metadatos PDF.

## Esqueleto mínimo

```latex
\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}          % pdfLaTeX: salida con guiones correctos
\usepackage{lmodern}             % fuente escalable
\usepackage[utf8]{inputenc}       % solo si tu LaTeX es antiguo (<2018)
\usepackage[spanish]{babel}
\usepackage{microtype}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{hyperref}             % cargar casi siempre al final

\title{Título}
\author{Autor}
\date{\today}

\begin{document}
\maketitle
\tableofcontents
\section{Introducción}\label{sec:intro}
Hola, \LaTeX{}.
\section{Conclusión}
Como se vio en la sección~\ref{sec:intro}...
\end{document}
```

## Reglas de decisión

| Situación | Decisión |
|---|---|
| Artículo o informe corto | `article` |
| Tesis o libro con capítulos | `book`, `report`, `memoir` o `scrbook` |
| Plantilla de universidad/revista | usa la clase oficial; no la reescribas |
| Presentación | `beamer` (ver `latex-graphics` para figuras) |
| Necesitas control fino de márgenes | `geometry` |
| Múltiples idiomas | `babel` o `polyglossia` (Xe/Lua) |

## Trampas frecuentes

- `hyperref` debe cargarse al final del preámbulo (con excepciones como `cleveref`).
- No cargues `inputenc` y `fontenc` a ciegas en LuaLaTeX/XeLaTeX: usa `fontspec`.
- Un `\label` debe ir después del `\caption` o del `\section`, no antes.
- `\include` fuerza salto de página; `\input` no.
- Los `%` finales de línea pegan texto; úsalos para evitar espacios no deseados.
- Los flotantes nunca deben depender de `[h]` a la fuerza: usa `[htbp]` y `\FloatBarrier` si hace falta.
- No uses `\\` para párrafos nuevos: deja una línea en blanco.

## Referencias

- `references/02-latex2e.md`: estructura, entornos, contadores, hooks, clases.
- `references/08-clases-plantillas.md`: clases, tesis, revistas, beamer.
- `references/10-tipografia-fuentes.md`: fuentes y codificación.
- `references/11-pdf-accesible.md`: metadatos, tagging y accesibilidad.
- Manual local: `texdoc usrguide`, `texdoc clsguide`, `texdoc latex2e`.
