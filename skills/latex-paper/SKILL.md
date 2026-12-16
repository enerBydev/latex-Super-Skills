---
name: latex-paper
description: >
  Artículos académicos y papers: clases de revista y conferencia, autores y
  afiliaciones, resumen, secciones, figuras y tablas, citas, envío,
  respuesta a revisores y arXiv.
  Use for academic papers: journal/conference classes, authors, abstract,
  sections, figures, tables, citations, submission, rebuttal and arXiv.
version: 0.3.1
requires: [latex-super-skills]
related: [latex-bib, latex-tables, latex-thesis]
sources: [ctan, latex-project-docs, biblatex, biber, overleaf-learn, tex-se]
---

# latex-paper — Artículos y papers

## Cuándo usar

- Escribir un paper para revista, congreso o workshop.
- Adaptar un manuscrito a la clase oficial de una editorial.
- Preparar la versión de revisión ciega, la respuesta a revisores o arXiv.

## Primero la clase, después el contenido

| Destino | Clase típica |
|---|---|
| IEEE | `IEEEtran` (`journal`, `conference`) |
| ACM | `acmart` (`sigconf`, `manuscript`) |
| Elsevier | `elsarticle` |
| Springer | `sn-jnl` o `svjour3` |
| APS | `revtex4-2` |
| LNCS | `llncs` |
| Genérico / borrador | `article` |

No edites el `.cls` de la editorial: personaliza tu preámbulo.

## Esqueleto genérico

```latex
\documentclass[11pt]{article}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{microtype}
\usepackage[margin=2.5cm]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{booktabs}
\usepackage{graphicx}
\usepackage[numbers]{natbib}
\usepackage[hidelinks]{hyperref}

\title{Título}
\author{A.~Autor\thanks{Universidad, \texttt{autor@ejemplo.org}}}
\date{\today}

\begin{document}
\maketitle
\begin{abstract}
  Problema, método, resultado y aportación en 150--250 palabras.
\end{abstract}
\noindent\textbf{Palabras clave:} LaTeX, reproducibilidad

\section{Introducción}
\section{Trabajo relacionado}
\section{Método}
\section{Experimentos}
\section{Conclusiones}
\bibliographystyle{plainnat}
\bibliography{referencias}
\end{document}
```

## Estructura que esperan los revisores

- Introducción: problema, hueco, contribución explícita.
- Trabajo relacionado: compara, no enumeres.
- Método: notación consistente y reproducibilidad.
- Experimentos: datos, baselines, métricas y ablación.
- Limitaciones y trabajo futuro, aunque no lo pidan.
- Apéndices para pruebas largas y detalles.

## Figuras, tablas y ecuaciones

- Una figura debe entenderse sola: caption autosuficiente.
- Tablas con `booktabs` (`\toprule`, `\midrule`, `\bottomrule`), sin
  líneas verticales.
- `\label` después de `\caption`.
- Exporta figuras vectoriales (PDF) o PNG a 300--600 dpi.
- Ecuaciones numeradas solo si las referencias después.
- Unidades con `siunitx`; no mezcles cifras y símbolos a mano.

## Citas y bibliografía

- `.bib` limpio: claves estables, DOI, título exacto, autores completos.
- `biblatex` o `natbib`, no ambos.
- Cita la fuente original, no la secundaria.
- Revisa el estilo exigido (numérico, autor-año, APA, IEEE).
- En revisión ciega, omite agradecimientos y auto-citas reveladoras.

## Envío

Checklist antes de subir:

- Página límite y tamaño de fuente de la convocatoria.
- PDF con fuentes embebidas y metadatos correctos.
- Figuras legibles en blanco y negro si hace falta.
- Sin marcas de borrador, comentarios ni `\todo`.
- Nombres, orden de autores y afiliaciones exactos.
- Material suplementario y código de reproducibilidad enlazados.

## Revisión y respuesta

- Reconoce cada comentario y responde con cambios concretos y página/línea.
- Agrupa revisiones si son similares, pero no ignores ninguna.
- Sé breve y factual; evita discutir con el revisor.
- Si un experimento no es posible, dilo y justifica.
- Prepara una versión con cambios resaltados o un diff de LaTeX.

## arXiv y difusión

- `arXiv` acepta LaTeX si compila con sus fuentes; sube el `.bib` o el
  `.bbl` según la editorial.
- Comprime figuras; verifica el PDF generado por arXiv.
- Mantén una versión `preprint` con la licencia elegida.

## Errores típicos

| Síntoma | Causa | Arreglo |
|---|---|---|
| `Undefined citation` | falta `.bib` o pasada | compila con bibliografía |
| `TeX capacity exceeded` | recursión o archivo enorme | revisa macros, divide |
| Figuras corridas | flotantes | `[t]`/`[htbp]` y `\FloatBarrier` |
| Overfull hbox | línea larga | `microtype`, `sloppy`, reescribe |
| Rechazo por formato | clase incorrecta | usa la clase oficial |

## Referencias

- `references/16-papers.md`: clases, estructura, envío y revisión.
- `references/06-bibliografia.md`: biblatex, biber y exportadores.
- `references/12-editorial-revistas.md`: estilo editorial y envío.
- `references/05-tablas.md`: tablas de resultados.
- Manual local: `texdoc acmart`, `texdoc IEEEtran`, `texdoc elsarticle`.