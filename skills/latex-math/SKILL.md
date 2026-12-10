---
name: latex-math
description: >
  Matemáticas en LaTeX: modo matemático, amsmath/mathtools, ecuaciones
  numeradas y alineadas, matrices, casos, operadores, delimitadores, símbolos,
  unicode-math y unidades siunitx. Úsala para escribir o depurar fórmulas.
  Use for LaTeX math: equations, align, cases, matrices, operators, amsmath,
  mathtools, unicode-math and siunitx.
version: 0.1.0
requires: [latex-super-skills]
related: [latex-tables]
sources: [ams-tex, unicode-math, siunitx, more-math-into-latex, tex-se]
---

# latex-math — Matemáticas

## Cuándo usar

- Ecuaciones en línea (`$...$`, `\(...\)`) o display (`\[...\]`).
- Entornos numerados, alineados, multilínea, casos y matrices.
- Definir operadores, símbolos o unidades nuevas.

## Recetas

```latex
\usepackage{amsmath, mathtools}

% ecuación numerada
\begin{equation}\label{eq:energia}
  E = mc^2
\end{equation}

% alineación por el signo =
\begin{align}
  (a+b)^2 &= a^2 + 2ab + b^2 \\
  e^{i\pi} + 1 &= 0
\end{align}

% sin número
\begin{equation*}
  \int_0^\infty e^{-x^2}\,dx = \frac{\sqrt{\pi}}{2}
\end{equation*}

% casos y matriz
\begin{equation}
  f(x) = \begin{cases}
    x^2 & x \ge 0,\\
    -x  & x < 0.
  \end{cases}
  \qquad
  A = \begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix}
\end{equation}

\DeclareMathOperator*{\argmax}{arg\,max}
```

## Reglas de decisión

| Necesitas | Usa |
|---|---|
| Una ecuación numerada | `equation` |
| Varias alineadas y numeradas | `align` |
| Varias sin número | `align*` |
| Línea partida larga | `multline` o `split` dentro de `equation` |
| Conjunto de casos | `cases` |
| Texto dentro de matemáticas | `\text{...}` (amsmath), no `\mbox` |
| Unidades y números | `siunitx`: `\qty{9.81}{m/s^2}` |
| Delimitadores que escalan | `\left( ... \right)` o `\bigl(...\bigr)` |

## Trampas frecuentes

- `$` dentro de un entorno matemático: “Missing $ inserted” casi siempre significa que hay un `_` o `^` fuera de modo matemático, o un comando matemático en texto.
- Usa `\ ,` `\,` `\quad` para espaciado; no metas espacios normales.
- `\\` solo dentro de entornos multilínea; fuera de ellos produce errores.
- No uses `eqnarray`: está obsoleto y espacia mal. Usa `align`.
- `\text` hereda la fuente del documento; `\mathrm` usa la fuente matemática romana.
- `unicode-math` solo con XeLaTeX/LuaLaTeX; es incompatible con `amssymb` y `mathtools` clásico, revisa su manual.
- Los entornos `align` no deben ir dentro de `equation` (produce doble numeración).

## Referencias

- `references/04-matematicas.md`
- `references/05-tablas.md` (números y unidades en tablas)
- `references/10-tipografia-fuentes.md` (unicode-math)
- Manual local: `texdoc amsmath`, `texdoc mathtools`, `texdoc siunitx`.
