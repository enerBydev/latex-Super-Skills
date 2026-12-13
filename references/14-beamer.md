---
id: ref-14-beamer
title: Presentaciones con beamer
sources: [beamer, pgf-tikz, latex-project-docs, texlive-local, overleaf-learn, tex-se]
last_verified: 2026-12-13
license: CC-BY-4.0
---

# 14 · Presentaciones con beamer

## Anatomía de un documento

```latex
\documentclass[aspectratio=169,10pt]{beamer}
\usetheme{Madrid}
\usecolortheme{whale}
\usefonttheme{professionalfonts}
\setbeamertemplate{navigation symbols}{}
\title[Charla]{Título completo}
\subtitle{Subtítulo}
\author[A.~Pérez]{Ana Pérez}
\institute[U]{Universidad}
\date{\today}
\titlegraphic{\includegraphics[width=3cm]{logo.pdf}}

\begin{document}
\frame{\titlepage}
\section{Introducción}
\begin{frame}{Agenda}\tableofcontents\end{frame}
\end{document}
```

- `aspectratio=169|1610|43|32` fija la proporción; algunos temas la
  sobrescriben.
- `10pt`/`11pt` escalan todo el diseño.
- `\section{}` alimenta la agenda y los headlines aunque no cree diapositivas.
- `\titlegraphic` requiere `graphicx`.

## Frames

| Forma | Uso |
|---|---|
| `\begin{frame}{Título}...\end{frame}` | explícita |
| `\frame{...}` | sin título |
| `\begin{frame}[fragile]` | código verbatim |
| `\begin{frame}[plain]` | sin header ni footer |
| `\begin{frame}[t]` | contenido alineado arriba |
| `\begin{frame}<1-3>` | restringe los pasos |
| `\begin{frame}[label=f]` | reutilizable con `\againframe` |

- `\frametitle{}` y `\framesubtitle{}` equivalen al argumento.
- No anides frames.
- Un frame saturado se desborda: divide el contenido, no bajes a `\tiny`.

## Overlays

- `\pause` corta el frame en pasos.
- Especificaciones: `<n>`, `<n->`, `<-m>`, `<n-m>`, `<+->`, `alert@+`.
- `\onslide<2->{...}`, `\only<2>{...}`, `\uncover<2->{...}`,
  `\visible`, `\invisible`.
- `\alt<2>{A}{B}` y `\temporal<2>{antes}{ahora}{después}`.
- `\item<2->` o `\item<2-3>` para listas.
- `\setbeamercovered{invisible|transparent|dynamic|highly dynamic}`.
- `\againframe<2->{f}` repite una frame etiquetada.
- `\begin{frame}[<+->]` avanza un paso por cada `\item` o `\pause`.
- `\hyperlink{label}{texto}` y `\beamerbutton{}` para navegación interna.

## Temas, colores y fuentes

- Temas incluidos: `default`, `Madrid`, `CambridgeUS`, `Berlin`, `Warsaw`,
  `Boadilla`, `Frankfurt`, `Singapore`; `metropolis` es un paquete aparte.
- `\usecolortheme{...}`: `default`, `whale`, `dolphin`, `beaver`, `seahorse`.
- `\usefonttheme{...}`: `default`, `professionalfonts`, `serif`,
  `structurebold`.
- `\setbeamertemplate{navigation symbols}{}` limpia la barra inferior.
- `\setbeamercolor{palette primary}{fg=white,bg=blue}` personaliza.
- `\setbeamertemplate{footline}{...}` para número de diapositiva propio.

## Layout

- `columns`/`column`: los anchos suman como máximo `\textwidth`; `[T]`, `[c]`,
  `[b]` controlan la alineación vertical.
- `block`, `alertblock` y `exampleblock` agrupan ideas.
- `\begin{overprint}` cambia un bloque sin mover el resto del frame.
- `\begin{beamercolorbox}[wd=...]{...}` para cajas propias.
- En beamer no hay flotantes útiles: usa `center` +
  `\includegraphics[width=.8\linewidth]{...}`.
- Espaciado: `\medskip`, `\small`, `\footnotesize`.

## Código

```latex
\usepackage{listings}
\begin{frame}[fragile]{Código}
\begin{lstlisting}[language=Python, basicstyle=\ttfamily\small]
def hola():
    return "mundo"
\end{lstlisting}
\end{frame}
```

- `[fragile]` es obligatorio para `verbatim`, `lstlisting` y similares.
- `minted` necesita `-shell-escape` y Python/Pygments.
- Para mostrar evolución: `\only<2>{\lstinputlisting{...}}`.
- Código en línea: `\texttt{}` o `\verb` dentro de `[fragile]`.

## Tablas

```latex
\begin{frame}{Resultados}
  \centering\small
  \begin{tabular}{lrr}
    \toprule
    Modelo & Exactitud & Tiempo \\
    \midrule
    Base & 0.81 & 12\,s \\
    Propuesto & 0.87 & 15\,s \\
    \bottomrule
  \end{tabular}
\end{frame}
```

- `booktabs` funciona sin problemas; evita líneas verticales.
- No uses el flotante `table`.
- Para tablas complejas, `tabularray`.

## Notas y handout

- `\setbeameroption{show notes}`, `{show notes on second screen=right}` o
  `{hide notes}`.
- `\note{...}` dentro del frame; solo se ve con la opción activa.
- `\documentclass[handout]{beamer}` elimina overlays y `\pause`.
- `beamerarticle` convierte la misma fuente en artículo:
  `\documentclass{article}\usepackage{beamerarticle}`.
- `\mode<article>{...}` y `\mode<presentation>{...}` separan contenido.
- Para notas en papel: `pgfpages` con `\setbeameroption{show notes}`.

## Compilación

- pdfLaTeX, XeLaTeX o LuaLaTeX; siempre dos pasadas.
- `latexmk -pdf` resuelve las pasadas.
- Para fuentes del sistema: XeLaTeX/LuaLaTeX + `fontspec`.
- Un PDF de respaldo `handout` evita improvisar si falla el proyector.

## Errores frecuentes

| Error | Causa | Arreglo |
|---|---|---|
| `Something's wrong--perhaps a missing \item` | lista mal cerrada con overlays | revisa `\item<...>` |
| `verbatim` no compila | frame sin `[fragile]` | añade la opción |
| Overfull vertical | demasiado contenido | divide el frame |
| Tema no encontrado | tema externo no instalado | instala el paquete |
| `\pause` dentro de `align` | overlay en entorno matemático | usa `\onslide` |
| Fuente no encontrada | `fontspec` con pdfLaTeX | cambia de motor |

## Checklist

- Una idea por diapositiva; máximo ~7 líneas.
- Títulos que afirman, no que etiquetan.
- Contraste alto y cuerpo ≥ 20pt.
- Figuras con caption legible y sin depender del color.
- Handout final sin pasos para el público.
- Ensayo cronometrado y plan B en PDF.