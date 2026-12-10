---
id: ref-01-nucleo-tex
title: Núcleo TeX y motores
sources: [tex-by-topic, knuth-tex, texlive-local, pdftex, xetex, luatex]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# 01 · Núcleo TeX y motores

## Qué es TeX

Un programa de dos caras: un **procesador de macros** y un **sistema de
composición tipográfica**. Lee caracteres, los convierte en tokens, expande
macros, construye párrafos y páginas, y escribe DVI (o PDF, según el motor).
LaTeX no es TeX “distinto”: es un **formato** (`latex.fmt`) hecho de macros
TeX encima del motor.

## Del byte al token

1. Entrada: bytes → líneas (se descarta el fin de línea).
2. Tokenización: cada carácter tiene un **catcode** (categoría).
3. Expansión: macros, condicionales, `\csname`, `\expandafter`.
4. Ejecución: asignaciones, cajas, párrafos, páginas.

Catcodes esenciales:

| Código | Significado | Carácter típico |
|---|---|---|
| 0 | escape | `\` |
| 1 / 2 | begin / end group | `{` `}` |
| 3 | math shift | `$` |
| 4 | alignment | `&` |
| 5 | end of line | salto |
| 6 | parameter | `#` |
| 7 / 8 | superscript / subscript | `^` `_` |
| 9 | ignored | |
| 10 | space | espacio |
| 11 | letter | `a`–`z` |
| 12 | other | resto |
| 13 | active | `~` |
| 14 | comment | `%` |

`\makeatletter` cambia `@` a letra (catcode 11) para poder usar macros internas
como `\@startsection`; `\makeatother` lo restaura. Por eso los `.sty` y `.cls`
lo usan.

## Macros

```tex
\def\saluda#1{Hola, #1.}
\saluda{mundo}

\def\concat#1#2{#1#2}
\edef\x{\concat{a}{b}}    % expande durante la definición
```

- `\def` no expande el cuerpo al definir.
- `\edef` (y `\xdef`) expanden todo lo expansible.
- `\expandafter\foo\bar` expande `\bar` antes de ejecutar `\foo`.
- `\csname nombre\endcsname` construye un nombre de control dinámicamente.
- `\the\count0`, `\number`, `\romannumeral` convierten números.

## Registros, cajas y pegamento

- Registros: contadores (`\count`), dimensiones (`\dimen`), pegamento
  (`\skip`), tokens (`\toks`), cajas (`\box`).
- Caja horizontal `\hbox`, vertical `\vbox`; `\setbox0=\hbox{...}` y
  `\wd0`, `\ht0`, `\dp0`.
- Glue (`\hskip`, `\vskip`, `\baselineskip`) más **penalties** determinan los
  cortes de línea y página; de ahí vienen overfull/underfull.
- Modos: vertical (párrafos/páginas), horizontal (texto), matemático.

## Grupos y alcance

`{ ... }` o `\begingroup ... \endgroup` limitan asignaciones. Un `\def` dentro
de un grupo desaparece al salir, salvo `\gdef` (global).

## Archivos y resolución de rutas

- `\input{archivo}` incluye contenido.
- `kpsewhich archivo.cls`, `kpsewhich -var-value TEXMFDIST`.
- Variables: `TEXINPUTS`, `TEXMFHOME`, `TEXMFDIST`.
- Estructura TeX Live: `texmf-dist/tex/latex/<pkg>/`, `doc/latex/<pkg>/`.

## Motores

| Motor | Salida | Rasgos |
|---|---|---|
| `tex` | DVI | Knuth original |
| `pdftex` | PDF/DVI | estándar en pdfLaTeX; microtipografía |
| `xetex` | PDF/DVI | Unicode nativo, fontconfig, OpenType |
| `luatex` | PDF/DVI | Lua embebido, fontloader, más lento/moderno |
| `eTeX` | DVI | primitivas extendidas (base de pdfTeX/LuaTeX) |
| `pTeX`/`upTeX` | DVI | japonés |

Formatos: `latex` (LaTeX2e), `pdflatex` (LaTeX sobre pdfTeX), `lualatex`,
`xelatex`, `tex` (plain), `context`, `latexmk` (driver, no motor).

## Diagnóstico primario

```tex
\show\foo          % muestra la definición
\meaning\foo       % la imprime como texto
\tracingmacros=1   % traza de expansión (¡enorme!)
\listfiles
```

## Por qué importa

Casi todo error raro de LaTeX es un problema de catcodes, expansión o
secuencia de macros. Entender `\def`, `\edef`, grupos y tokens convierte
“no compila” en una causa concreta.
