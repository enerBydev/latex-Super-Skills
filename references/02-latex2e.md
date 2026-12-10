---
id: ref-02-latex2e
title: LaTeX2e: estructura, clases, paquetes y hooks
sources: [latex-project-docs, latex2e-help-texinfo, texlive-local]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# 02 · LaTeX2e

## Modelo mental

LaTeX2e es un conjunto de macros sobre TeX que añade:
clases y paquetes, entornos, contadores, flotantes, referencias,
listas, y una interfaz de usuario estable. Todo es TeX debajo: si entiendes
grupos y macros (`01-nucleo-tex.md`), entiendes los errores.

## Estructura de un documento

```latex
\documentclass[opciones]{clase}
% preámbulo: paquetes y configuración
\begin{document}
% cuerpo
\end{document}
```

- **Clases**: `article`, `report`, `book`, `letter`, `beamer`, `memoir`,
  `scrartcl`/`scrbook` (KOMA), clases de revistas.
- **Opciones**: `10pt/11pt/12pt`, `a4paper`, `twocolumn`, `oneside/twoside`,
  `draft`, `landscape`; las clases propias añaden más.
- **Paquetes**: `\usepackage[opciones]{pkg}`. Mismo paquete una vez; las
  opciones se acumulan por `\PassOptionsToPackage`.

## Entornos y comandos

```latex
\newenvironment{nota}[1][Nota]{%
  \begin{quote}\textbf{#1:}}{\end{quote}}

\NewDocumentCommand{\saluda}{m O{mundo}}{Hola, #2 (#1).}
```

Orden de preferencia moderno: `\NewDocumentCommand` (xparse, ya en el kernel)
> `\newcommand` > `\def` (solo en código interno).

## Contadores, longitudes y cajas

- `\newcounter`, `\setcounter`, `\addtocounter`, `\refstepcounter`,
  `\arabic`, `\roman`, `\fnsymbol`.
- `\newlength`, `\setlength`, `\addtolength`, `\settowidth`, `\stretch`.
- `\mbox`, `\makebox`, `\parbox`, `\raisebox`, `\rule` para cajas de texto.

## Flotantes y referencias

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=.7\linewidth]{x.pdf}
  \caption{...}\label{fig:x}
\end{figure}

Véase la Figura~\ref{fig:x} y la Sección~\ref{sec:intro}.
```

- `\label` va **después** de `\caption` (o de `\section`).
- `cleveref`: `\cref{fig:x}` genera “figura 1”.
- `placeins`/`\FloatBarrier` controla dónde pueden flotar.
- Para flotantes dobles: `figure*` en dos columnas.

## Hooks modernos (LaTeX ≥ 2020)

```latex
\AddToHook{cmd/section/before}{\clearpage}
\AddToHook{env/figure/begin}{\centering}
```

Puntos: `begindocument`, `enddocument`, `shipout/background`, `file/...`.
Es la forma recomendada de extender sin parchear comandos.

## Escribir clases y paquetes

- `\ProvidesClass{mi.cls}[2026/01/01 v1.0 Mi clase]`
- Carga base: `\LoadClass{article}`, `\LoadClassWithOptions`.
- Dependencias: `\RequirePackage{...}`.
- Opciones: `\DeclareOption{...}`, `\ProcessOptions\relax`, o
  `\DeclareOption*{\PassOptionsToClass{\CurrentOption}{article}}`.
- Internals: `\makeatletter ... \makeatother` para usar `@`.
- Documentación: `.dtx` + `docstrip` + `ltxdoc` (o `l3doc`).
- Manuales: `texdoc clsguide`, `texdoc usrguide`, `texdoc source2e`.

## Errores clásicos del núcleo

| Síntoma | Causa |
|---|---|
| `Missing \begin{document}` | texto o comando no definido antes de empezar |
| `\paragraph ended before ... was complete` | argumento sin cerrar |
| `There's no line here to end` | `\\` al principio de un párrafo |
| `Extra \endgroup` | grupo desbalanceado |
| `LaTeX Error: Environment X undefined` | falta el paquete o el nombre tiene typo |
| `Command \foo already defined` | colisión de paquetes; renombra o usa `\providecommand` |

## Buenas prácticas

- Preámbulo en un solo lugar; un archivo por capítulo (`\input`).
- `\graphicspath{{figuras/}}`.
- Nombres de etiqueta con prefijo: `sec:`, `fig:`, `tab:`, `eq:`.
- Paquetes cargados en orden: primero los de configuración, `hyperref` casi al final, `cleveref` después de `hyperref`.
- Evita paquetes que redefinen comandos del kernel sin necesidad.
