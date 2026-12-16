---
name: latex-beamer
description: >
  Presentaciones con beamer: frames, overlays, temas, columnas, bloques,
  listas incrementales, notas del orador, handout y figuras. Úsala para
  preparar charlas, clases o defensas en diapositivas.
  Use for beamer slides: frames, overlays, themes, columns, speaker notes,
  handout mode and presentation figures.
version: 0.3.1
requires: [latex-super-skills]
related: [latex-graphics, latex-paper]
sources: [beamer, pgf-tikz, latex-project-docs, texlive-local, overleaf-learn]
---

# latex-beamer — Presentaciones

## Cuándo usar

- Charlas, clases, defensas de tesis o pósteres en PDF.
- Diapositivas con aparición por pasos, columnas, bloques o código.
- Convertir un paper o un capítulo de tesis en una presentación corta.

## Esqueleto mínimo

```latex
\documentclass[aspectratio=169,10pt]{beamer}
\usetheme{Madrid}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\title{Título}
\author{Autor}
\date{\today}

\begin{document}
\frame{\titlepage}

\begin{frame}{Resultados}
  \begin{itemize}[<+-| alert@+>]
    \item Primero
    \item Segundo
  \end{itemize}
\end{frame}
\end{document}
```

## Reglas de decisión

| Situación | Decisión |
|---|---|
| Defensa de tesis | tema sobrio; genera un `handout` al final |
| Clase o tutorial | bloques `block`/`example` y overlays |
| Charla con código | `listings` (pdfLaTeX) o `minted` (shell escape) |
| Póster | `beamerposter` o `tikzposter`, no frames |
| Menos pasos para imprimir | `\documentclass[handout]{beamer}` |
| Solo el texto | `\mode<article>` o la clase `beamerarticle` |

## Overlays

- `\pause`, `\only<2>{...}`, `\uncover<2->{...}`, `\onslide<2->`.
- `\item<1->` y listas `[<+-| alert@+>]`.
- `\begin{frame}<1-3>[label=f]{...}` reutiliza una frame: `\againframe<2>{f}`.
- `\alt<2>{forma 2}{forma 1}` cambia el contenido según el paso.
- `\only` no reserva espacio; `\uncover` sí. Elige según si la diapositiva
  debe saltar o mantenerse estable.

## Columnas, bloques y figuras

```latex
\begin{frame}{Dos columnas}
  \begin{columns}[T]
    \begin{column}{0.48\textwidth}
      \begin{block}{Idea}
        Texto
      \end{block}
    \end{column}
    \begin{column}{0.48\textwidth}
      \includegraphics[width=\linewidth]{figura.pdf}
    \end{column}
  \end{columns}
\end{frame}
```

- En beamer no uses flotantes `figure`: `center` + `\includegraphics`.
- `columns[T]` alinea arriba; `[c]` centra; `[b]` alinea abajo.
- Entornos `block`, `alertblock` y `exampleblock` para jerarquía visual.
- Tablas anchas: `\footnotesize`, `booktabs` o `tabularray`; evita `\resizebox`
  salvo último recurso.

## Notas y modo handout

```latex
\mode<presentation>{\usetheme{Madrid}}
\setbeameroption{show notes on second screen=right}
\note{Lo que dirás en voz alta.}
```

- `\note{}` solo aparece con la opción de notas activada.
- `handout` elimina overlays y `\pause`.
- `\setbeamercovered{transparent}` muestra el contenido futuro atenuado.
- Compila dos veces: la segunda pasada fija numeración y posiciones.

## Trampas frecuentes

- `verbatim` dentro de una frame exige `\begin{frame}[fragile]`.
- `\label`/`\ref` funcionan, pero no cruces `\pause` entre ambos.
- Un `%` al final de línea evita espacios que desalinean overlays.
- Los temas externos (p. ej. `metropolis`) no vienen en TeX Live base:
  instálalos o usa un tema incluido.
- Fuentes con XeLaTeX/LuaLaTeX: `fontspec`; con pdfLaTeX: `lmodern` o `T1`.
- Overfull en tablas: reduce columnas antes que encoger la fuente.
- Proyector 4:3: `aspectratio=43`.

## Referencias

- `references/14-beamer.md`: frames, overlays, temas, notas y checklist.
- `references/07-graficos.md`: TikZ y figuras para diapositivas.
- `references/10-tipografia-fuentes.md`: fuentes según el motor.
- Manual local: `texdoc beamer`, `texdoc beamerthemeMadrid`.