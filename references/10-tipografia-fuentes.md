---
id: ref-10-tipografia-fuentes
title: Tipografía, fuentes y codificación
sources: [fontspec, unicode-math, latex-project-docs, texlive-local, bringhurst]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# 10 · Tipografía y fuentes

## Dos mundos

- **pdfLaTeX**: fuentes TeX/macros, `fontenc` (T1), paquetes de fuentes.
- **XeLaTeX/LuaLaTeX**: fuentes del sistema, OpenType, `fontspec`.

No mezcles `fontspec` con pdfLaTeX: error `Package fontspec requires XeTeX or
LuaTeX`.

## pdfLaTeX

```latex
\usepackage[T1]{fontenc}      % guiones y acentos correctos
\usepackage{lmodern}         % Latin Modern (escalable)
\usepackage{microtype}       % microtipografía
```

Alternativas de fuente (una sola familia): `newtxtext,newtxmath`,
`mathpazo`, `libertine`, `kpfonts`, `fourier`, `charter`.

## XeLaTeX / LuaLaTeX con fontspec

```latex
\usepackage{fontspec}
\setmainfont{Libertinus Serif}
\setsansfont{Libertinus Sans}
\setmonofont{Libertinus Mono}[Scale=0.85]
\newfontfamily\headingfont{TeX Gyre Pagella}

% características OpenType
\setmainfont{Libertinus Serif}[
  Ligatures=TeX,
  Numbers=OldStyle,
  SmallCapsFeatures={Letters=SmallCaps},
]
```

- `\bfseries`, `\itshape`, `\scshape` siguen funcionando.
- `fc-list | grep -i fuente` para ver qué está instalado.
- `\setmonofont` con `Scale=MatchLowercase` alinea tamaños.

## unicode-math

```latex
\usepackage{unicode-math}
\setmathfont{Latin Modern Math}
% o \setmathfont{XITS Math}, Libertinus Math, STIX Two Math
```

Reemplaza `amssymb`; revisa compatibilidad con paquetes matemáticos antiguos.

## Tamaños e interlineado

```latex
\fontsize{11}{13.2}\selectfont
\usepackage{setspace}
\onehalfspacing
\linespread{1.15}
```

Para títulos y tablas: `\large`, `\small`, `\footnotesize`, `\scriptsize`.

## Microtipo y justificación

```latex
\usepackage{microtype}
\setlength{\emergencystretch}{3em}
```

`microtype` mejora la justificación (protrusión y expansión). La expansión
funciona en pdfTeX/LuaTeX; en XeTeX suele limitarse a protrusión.

Hifenación: `babel` (español) define los patrones. Para excepciones:
`\hyphenation{pa-la-bra}`.

## Tipografía correcta

- Guiones: `-` guion, `--` raya corta (rango), `---` raya larga (inciso).
- Comillas latinas: `` ``texto'' `` o `\enquote{texto}` (csquotes).
- Puntos suspensivos: `\ldots` o `…` (con unicode).
- Espacio duro: `~` (`Figura~\\ref{...}`, `Sr.~Pérez`).
- Unidades: `\,` entre número y unidad o `siunitx`.
- No uses `\\` para párrafos; deja línea en blanco.
- Evita líneas de más de ~75 caracteres por columna (medida tipográfica).
- Captions y notas al pie: `\footnotesize` si el diseño lo permite.
- Cursiva para énfasis, no subrayado (`\uline` de ulem solo si es requisito).

## Licencias de fuentes

La mayoría de las fuentes TeX son libres, pero con condiciones: GUST Font
License (Latin Modern, TeX Gyre), OFL (Libertinus, Fira, Source), Knuth
(Computer Modern). Revisa `NOTICE`/`LICENSE` antes de redistribuir.

## Problemas frecuentes

| Síntoma | Causa | Arreglo |
|---|---|---|
| `Font ... not loadable` | fuente ausente/bitmap | instala la fuente o usa lmodern |
| `Font shape ... undefined` | combinación no existe | `\DeclareFontShape` o elige otra |
| `Package fontspec requires XeTeX` | motor incorrecto | compila con Xe/Lua |
| Acentos rotos | encoding | T1 + utf8 (pdfTeX) o fontspec |
| `Too many fonts` | mezcla excesiva | limita familias |
| Fuente bitmap en el PDF | Type3 | usa Type1/OpenType (`pdffonts` para comprobar) |

Comprobación del PDF: `pdffonts doc.pdf` (todas embebidas, sin Type3).
