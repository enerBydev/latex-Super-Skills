---
id: ref-02-latex2e
title: LaTeX2e: estructura, clases, paquetes y hooks
sources: [latex-project-docs, latex2e-help-texinfo, texlive-local]
last_verified: 2026-12-13
license: CC-BY-4.0
---

# 02 · LaTeX2e

## Modelo mental

LaTeX2e es un conjunto de macros sobre TeX que añade clases, paquetes,
entornos, contadores, flotantes, referencias y una interfaz de usuario
estable. El núcleo es el *kernel*; una clase (`.cls`) y los paquetes
(`.sty`) se cargan encima. Todo sigue siendo TeX: grupos, macros y
catcodes explican la mayoría de los errores (ver `01-nucleo-tex.md`).

`\documentclass` carga una clase y `\usepackage` un paquete. La opción
`\listfiles` escribe en el log las versiones de todo lo cargado; úsala
antes de preguntar por un error raro.

## Estructura de un documento

```latex
\documentclass[11pt,a4paper]{book}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage{geometry}
\geometry{margin=2.5cm}
\usepackage{hyperref}
\includeonly{cap1,cap3}       % solo estos \include
\title{Título}
\author{Autora}
\date{\today}
\begin{document}
\frontmatter
\maketitle
\tableofcontents
\mainmatter
\include{cap1}
\include{cap2}
\appendix
\include{apendice}
\backmatter
\end{document}
```

- `\input{archivo}` inserta texto sin cortes de página ni `.aux` propio;
  `\include{archivo}` hace un `\clearpage` y usa `archivo.aux`.
  `\includeonly` acelera la compilación selectiva.
- `\frontmatter`, `\mainmatter` y `\backmatter` existen en clases de
  libro (romanos, árabes, apéndices); en `article` no están definidos.
- `\tableofcontents`, `\listoffigures` y `\listoftables` necesitan dos
  pasadas. `\setcounter{tocdepth}{2}` limita la profundidad.
- `\appendix` cambia la numeración de secciones a letras.
- `\jobname` es el nombre base del trabajo; `\jobname.aux`, `\jobname.log`
  y `\jobname.pdf` son los artefactos habituales.

## Clases, opciones y paquetes

Las opciones de `\documentclass` las consume la clase; las de
`\usepackage` el paquete. Si dos paquetes piden opciones distintas para
el mismo paquete, LaTeX da `Option clash for package`.

```latex
\PassOptionsToPackage{svgnames}{xcolor}
\PassOptionsToClass{10pt}{article}
\usepackage[rojo]{mipkg}
```

- `\PassOptionsToPackage` debe ir **antes** de cargar el paquete.
- `\RequirePackage` es la versión para clases y paquetes; `\usepackage`
  es para documentos.
- `\ExecuteOptions{...}` fija opciones por defecto en una clase.
- `\ProcessOptions` ejecuta opciones en el orden declarado;
  `\ProcessOptions*` respeta el orden en que el usuario las pasó.
- `\DeclareOption*{...}` captura las opciones desconocidas; en una clase
  se suele reenviar a la clase base con
  `\PassOptionsToClass{\CurrentOption}{article}`.

## Entornos y comandos

```latex
\newenvironment{nota}[1][Nota]{%
  \begin{quote}\textbf{#1:}}{\end{quote}}

\NewDocumentEnvironment{aviso}{O{Aviso} m}{%
  \begin{quote}\textbf{#1:} #2}{\end{quote}}

\NewDocumentCommand{\saluda}{m O{mundo}}{Hola, #2 (#1).}
\newcommand{\R}{\mathbb{R}}
\providecommand{\foo}{valor por defecto}
```

- `\newenvironment{nombre}[n][default]{inicio}{fin}` define un entorno
  con n argumentos; el último puede ser opcional.
- `\NewDocumentEnvironment{nombre}{espec}{inicio}{fin}` es la interfaz
  moderna (xparse, ya en el kernel).
- Especificadores útiles de `\NewDocumentCommand`: `m` (obligatorio),
  `o` (opcional), `O{def}` (opcional con valor), `s` (estrella),
  `d<>` (delimitador), `v` (verbatim).
- `\providecommand` solo define si no existe; `\newcommand` falla si ya
  existe; `\renewcommand` falla si no existe.
- `\DeclareRobustCommand` y `\MakeRobust` evitan que un comando se
  rompa en `.toc`, cabeceras o marcadores PDF.
- Dentro de un entorno, termina con `\par` si necesitas cerrar párrafo;
  `\ignorespacesafterend` evita espacios parásitos tras `\end{...}`.
- `\newif\ifborrador` + `\borradortrue`/`\borradorfalse` es la forma
  clásica de declarar un booleano.

## Contadores, longitudes y cajas

```latex
\newcounter{ejemplo}[section]
\renewcommand{\theejemplo}{\thesection.\arabic{ejemplo}}
\stepcounter{ejemplo}\theejemplo
\refstepcounter{ejemplo}\label{ej:uno}

\newlength{\colchon}
\setlength{\colchon}{6pt}
\settowidth{\colchon}{Hola}
\addtolength{\colchon}{\dimexpr2\fboxsep\relax}
\the\colchon

\newsavebox{\micaja}
\sbox{\micaja}{\parbox{0.8\linewidth}{Texto en una caja}}
\usebox{\micaja}
```

- Contadores: `\newcounter`, `\setcounter`, `\addtocounter`,
  `\stepcounter`, `\refstepcounter`, `\value`, `\arabic`, `\roman`,
  `\fnsymbol`.
- `\refstepcounter` fija `\@currentlabel`; por eso `\label` justo
  después captura el número correcto.
- Longitudes: `\newlength`, `\setlength`, `\addtolength`,
  `\settowidth`, `\settoheight`, `\settodepth`; `\dimexpr` y
  `\glueexpr` calculan dimensiones y pegamento; `\stretch{n}` y `\fill` reparten
  espacio.
- Cajas: `\mbox`, `\makebox[ancho][alineación]{...}`, `\parbox`,
  `\raisebox{altura}[sobresalida][profundidad]{...}`, `\rule`,
  `\fbox`, `\framebox`, `\savebox`/`\usebox`.
- `\wd\micaja`, `\ht\micaja` y `\dp\micaja` consultan ancho, altura y
  profundidad de una caja guardada.

## Flotantes y referencias

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=.7\linewidth]{x.pdf}
  \caption{Descripción corta}\label{fig:x}
\end{figure}

Véase la Figura~\ref{fig:x}, la Sección~\ref{sec:intro}
y la ecuación~\eqref{eq:uno}. También \cref{fig:x}.
```

- `\label` va **después** de `\caption` (o de `\section`) para
  capturar el número correcto.
- `\caption[Corto]{Largo}` usa `Corto` en la lista de figuras.
- `[htbp]` es una sugerencia, no una orden. `[H]` (paquete `float`)
  fuerza la posición; `\FloatBarrier` (placeins) vacía flotantes pendientes.
- `figure*` y `table*` ocupan las dos columnas en un documento a dos
  columnas.
- `\clearpage` fuerza la salida de flotantes; `\cleardoublepage` además
  empieza en página impar.
- `cleveref`: `\cref{fig:x}` escribe “figura 1”; `\Cref` capitaliza.
  Carga `hyperref` antes de `cleveref`.
- `\autoref{sec:x}` (hyperref) usa el nombre del tipo; `\nameref` el título.
- `\captionof{figure}{...}` (caption) permite un pie fuera de un flotante.

## Página, cabeceras y secciones

```latex
\usepackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{Título corto}
\fancyfoot[C]{\thepage}
\renewcommand{\headrulewidth}{0pt}

\setlength{\parindent}{1em}
\setlength{\parskip}{2pt}
\raggedbottom
\linespread{1.05}\selectfont
```

- `\pagestyle{plain|empty|fancy}` y `\thispagestyle{...}` cambian la
  página actual.
- `geometry` controla márgenes; `\raggedbottom` evita estirar páginas
  con poco contenido, `\flushbottom` las iguala.
- `\section*{...}` no numera ni añade al índice; `\addcontentsline` lo
  añade manualmente.
- `\title`, `\author`, `\date`, `\maketitle`; `\thanks` va dentro
  del autor y genera una nota.

## Hooks modernos (LaTeX ≥ 2020)

```latex
\AddToHook{begindocument}{\tableofcontents}
\AddToHook{cmd/section/before}[mipkg]{\clearpage}
\AddToHook{env/figure/begin}{\centering}
\AddToHook{package/hyperref/after}{\RequirePackage{cleveref}}
\AddToHookNext{begindocument}{\typeout{Primera pasada}}
\RemoveFromHook{cmd/section/before}[mipkg]
```

- Sintaxis: `\AddToHook{hook}[etiqueta]{código}`; la etiqueta permite
  eliminar solo ese código con `\RemoveFromHook{hook}[etiqueta]`.
- `\AddToHookNext{hook}{código}` ejecuta una vez y se borra.
- Hooks habituales: `begindocument`, `enddocument`,
  `shipout/background`, `shipout/foreground`, `cmd/<comando>/before|after`,
  `env/<entorno>/begin|end`, `package/<paquete>/after`,
  `class/<clase>/after`.
- Son preferibles a parchear comandos con `\let` o `\renewcommand`; varios
  paquetes pueden añadir código al mismo hook sin pisarse.
- `\AtBeginDocument` y `\AtEndDocument` siguen siendo válidos para casos
  simples.

## Escribir clases y paquetes

```latex
% miarticle.cls
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{miarticle}[2026/12/13 v1.0 Mi clase]
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{article}}
\ProcessOptions\relax
\LoadClass{article}
\RequirePackage{geometry}
\geometry{margin=2cm}
\endinput
```

```latex
% mipkg.sty
\NeedsTeXFormat{LaTeX2e}
\ProvidesPackage{mipkg}[2026/12/13 v1.0 Mi paquete]
\RequirePackage{xcolor}
\newif\ifmipkg@rojo
\DeclareOption{rojo}{\mipkg@rojotrue}
\DeclareOption*{\PackageWarning{mipkg}{Opción desconocida: \CurrentOption}}
\ProcessOptions\relax
\newcommand{\mipkgcolor}{black}
\ifmipkg@rojo \renewcommand{\mipkgcolor}{red}\fi
\newcommand{\mipkg}[1]{\textcolor{\mipkgcolor}{#1}}
\endinput
```

- `\ProvidesClass`/`\ProvidesPackage` declaran nombre, fecha y versión.
- `\@ifpackageloaded{hyperref}{...}{...}` y `\@ifundefined{foo}{...}{...}`
  permiten código condicional; requieren `\makeatletter ... \makeatother`.
- `\LoadClassWithOptions{article}` reenvía las opciones de tu clase;
  `\LoadClass{article}` no.
- Documentación de paquetes: `.dtx` + `.ins` + `docstrip`, con `ltxdoc`
  o `l3doc`. `texdoc clsguide`, `texdoc usrguide`, `texdoc source2e`.

## Errores clásicos del núcleo

| Síntoma | Causa | Arreglo |
|---|---|---|
| `Missing \begin{document}` | texto o comando antes de `\begin{document}` | mueve el contenido al cuerpo |
| `\paragraph ended before ... was complete` | argumento sin cerrar | cierra llaves y párrafos |
| `There's no line here to end` | `\\` al principio de un párrafo | elimina el `\\` |
| `Extra \endgroup` | grupo desbalanceado | revisa `\begin`/`\end` y llaves |
| `Environment X undefined` | falta el paquete o hay typo | carga el paquete o corrige el nombre |
| `Command \foo already defined` | colisión de paquetes | renombra o usa `\providecommand` |
| `Option clash for package x` | dos opciones distintas | unifica con `\PassOptionsToPackage` |
| `\caption outside float` | pie fuera de figura/tabla | usa `\captionof` o un flotante |
| `\begin{itemize} ... ended by \end{document}` | entorno sin cerrar | cierra en orden |
| `Something's wrong--perhaps a missing \item` | lista mal formada | añade `\item` |

## Buenas prácticas

- Preámbulo ordenado: clase, codificación y fuente, geometría, paquetes
  generales, `hyperref` casi al final, `cleveref` después.
- Un archivo por capítulo con `\include`; `\graphicspath{{figuras/}}`.
- Etiquetas con prefijo: `sec:`, `fig:`, `tab:`, `eq:`, `alg:`.
- No redefinas comandos del kernel sin necesidad; usa hooks o
  `\NewDocumentCommand`.
- Compila con `latexmk -pdf -interaction=nonstopmode` y revisa el primer
  error del log, no el último.
