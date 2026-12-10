---
id: ref-04-matematicas
title: Matemáticas en LaTeX
sources: [ams-tex, unicode-math, siunitx, more-math-into-latex, tex-se, latex-project-docs]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# 04 · Matemáticas

## Modos y entornos

```latex
$x+y$  \(x+y\)                 % en línea
\[ x+y \]                      % display sin número
\begin{equation} x+y \end{equation}
```

Con `amsmath`:

| Entorno | Uso |
|---|---|
| `equation` | una línea numerada |
| `align` / `align*` | varias líneas alineadas por `&` |
| `gather` | varias líneas centradas |
| `multline` | una línea larga partida |
| `split` | dentro de `equation`, alineación sin número propio |
| `cases` | casos con llave |
| `matrix`, `pmatrix`, `bmatrix`, `vmatrix`, `Vmatrix` | matrices |
| `smallmatrix` | matriz en línea |
| `alignat` | alineación con varios pares de columnas |

`\allowdisplaybreaks` permite cortes de página en `align`.
`\intertext{texto}` (amsmath) y `\shortintertext` (mathtools) insertan prosa
entre líneas.

## Numeración y etiquetas

```latex
\begin{equation}\label{eq:energia}
  E = mc^2 \tag{E}
\end{equation}
\begin{align}
  a &= b \notag \\
  c &= d
\end{align}
```

- `\label` dentro del entorno, después de lo que numera.
- `\tag{...}` sustituye el número; `\tag*{...}` sin paréntesis.
- `\ref{eq:energia}` / `\eqref{eq:energia}` / `\cref{eq:energia}`.

## Símbolos, operadores y delimitadores

```latex
\usepackage{amsmath, amssymb, mathtools}
\DeclareMathOperator{\argmax}{arg\,max}
\DeclareMathOperator*{\argmin}{arg\,min}   % límites debajo en display

\mathbb{R}, \mathcal{L}, \mathfrak{g}, \boldsymbol{\beta}, \bm{x}
\left( \frac{a}{b} \right)^2
\Bigl[ x \Bigr] \quad \bigl\{ y \bigr\}
```

- `\left...\right` escala automáticamente, pero puede añadir espacio extra:
  para fórmulas simples prefiere `\bigl...\bigr`.
- `\mathbin`, `\mathrel`, `\mathop`, `\mathord` ajustan la clasificación.
- `\operatorname{sen}` para operadores ad hoc.

## Espaciado

| Comando | Ancho |
|---|---|
| `\,` | fino |
| `\:` o `\>` | medio |
| `\;` | grueso |
| `\!` | negativo |
| `\quad` / `\qquad` | 1em / 2em |

No uses espacios normales dentro de matemáticas: se ignoran.

## Fracciones, raíces, integrales

```latex
\frac{a}{b} \dfrac{a}{b} \tfrac{a}{b} \cfrac{1}{1+\cfrac{1}{x}}
\sqrt[n]{x}
\sum_{i=0}^{n} x_i \int_0^\infty e^{-x}\,dx
\lim_{x\to 0} f(x)
```

- `\dfrac` en línea para fracciones grandes; `\tfrac` para pequeñas.
- `\substack{i=0\\j=0}` para subíndices múltiples.
- `\xrightarrow{f}` (amsmath) para flechas con etiqueta.

## Texto dentro de matemáticas

```latex
\text{si } x>0, \quad \mbox{para todo } x
```

`\text` sigue el tamaño y estilo actuales; `\mbox` no. No metas texto en
matemáticas sin `\text`/`\mathrm`.

## unicode-math (XeLaTeX/LuaLaTeX)

```latex
\usepackage{fontspec}
\usepackage{unicode-math}
\setmainfont{Latin Modern Roman}
\setmathfont{Latin Modern Math}
```

- Reemplaza `amssymb`; no cargues ambos.
- Comandos: `\symbf` (negrita), `\symit`, `\symcal`, `\symbb`, `\symrm`.
- Algunos paquetes matemáticos clásicos no están adaptados: revisa el manual
  y compila un MWE antes de confiar.
- Puedes usar símbolos Unicode directamente (`α`, `≤`) si la fuente los tiene.

## Unidades con siunitx

```latex
\usepackage{siunitx}
\qty{9.81}{m/s^2}        % moderno
\num{1.23e4}
\ang{45}
\qtyrange{10}{20}{kHz}
```

En tablas: `S[table-format=2.2]` (ver `05-tablas.md`).

## Entornos de teorema

```latex
\usepackage{amsthm}
\newtheorem{teorema}{Teorema}[section]
\newtheorem{lema}[teorema]{Lema}
\theoremstyle{definition}
\newtheorem{definicion}{Definición}
\begin{teorema}[Pitágoras] ... \end{teorema}
\begin{proof} ... \end{proof}
```

`thmtools` permite estilos y `\listoftheorems`.

## Errores frecuentes

| Error | Causa | Arreglo |
|---|---|---|
| `Missing $ inserted` | `_`, `^`, `\frac` en texto | entorno matemático o `\text{}` |
| `Double subscript` | `x_1_2` | `x_{1,2}` o `x_{1_2}` |
| `Misplaced alignment tab` | `&` fuera de entorno | usa `align`/`tabular` |
| `Limit controls must follow a math operator` | `\limits` tras no-operador | `\sum\limits` o `\mathop{...}\limits` |
| `\eqno` / doble numeración | `align` dentro de `equation` | usa `split` |
| `Package amssymb Error` con unicode-math | incompatibilidad | quita `amssymb` |

## Buenas prácticas

- Define macros semánticas (`\newcommand{\R}{\mathbb{R}}`) en un solo lugar.
- Evita `eqnarray` (espaciado roto y números duplicados).
- Un `align` por bloque lógico; no alinees todo el documento en un solo entorno.
- Comprueba el PDF, no solo que compile: límites, delimitadores y saltos.
