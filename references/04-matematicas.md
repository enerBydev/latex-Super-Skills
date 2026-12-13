---
id: ref-04-matematicas
title: Matemáticas en LaTeX
sources: [ams-tex, unicode-math, siunitx, more-math-into-latex, tex-se, latex-project-docs]
last_verified: 2026-12-13
license: CC-BY-4.0
---

# 04 · Matemáticas

## Modos y entornos

```latex
$x+y$  \(x+y\)                 % en línea
\[ x+y \]                      % display sin número
\begin{equation} x+y \end{equation}
```

- `$...$` y `\(...\)` son modo matemático en línea; `\(...\)` es la
  forma LaTeX recomendada. `$$...$$` es una primitiva de TeX con peor
  espaciado: usa `\[...\]` o `displaymath`.
- `\ensuremath{...}` permite que una macro funcione en texto y en mate.
- `\begin{equation}` numera; `equation*` (amsmath) no. Para varias líneas usa
  `amsmath`.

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
| `aligned`, `gathered` | versiones para usar dentro de otra fórmula |
| `dcases`, `rcases` | casos con llave izquierda/derecha (mathtools) |

`\allowdisplaybreaks` permite cortes de página en `align`.
`\intertext{texto}` (amsmath) y `\shortintertext` (mathtools) insertan prosa
entre líneas.

```latex
\begin{align}
  A &= B \\
  \intertext{y por tanto}
  C &= D \\
  \shortintertext{si acaso}
  E &= F
\end{align}
```

## Numeración y etiquetas

```latex
\begin{equation}\label{eq:energia}
  E = mc^2 \tag{E}
\end{equation}
\begin{align}
  a &= b \notag \\
  c &= d \label{eq:cd}
\end{align}
\begin{subequations}\label{eq:grupo}
\begin{align}
  x &= 1 \label{eq:x}\\
  y &= 2 \label{eq:y}
\end{align}
\end{subequations}
```

- `\label` dentro del entorno, después de lo que numera.
- `\tag{...}` sustituye el número; `\tag*{...}` lo imprime sin paréntesis.
  `\tag` **no incrementa** el contador de ecuación: si lo mezclas con
  numeración automática y `hyperref`, pueden repetirse destinos PDF
  (`destination ... already used`). Úsalo en ecuaciones aisladas o revisa
  el log.
- `\notag` (o `\nonumber`) quita el número de una línea.
- `\ref{eq:x}`, `\eqref{eq:x}` (añade paréntesis) y `\cref{eq:x}`
  (cleveref, con nombre del tipo).
- `\subequations` numera como 3a, 3b…; `\theparentequation` guarda el
  número padre.
- `\numberwithin{equation}{section}` (amsmath) numera por sección.

## Símbolos, operadores y delimitadores

```latex
\usepackage{amsmath, amssymb, mathtools}
\usepackage{bm}
\DeclareMathOperator{\argmax}{arg\,max}
\DeclareMathOperator*{\argmin}{arg\,min}   % límites debajo en display
\DeclarePairedDelimiter{\abs}{\lvert}{\rvert}

\mathbb{R}, \mathcal{L}, \mathfrak{g}, \boldsymbol{\beta}, \bm{x}
\left( \frac{a}{b} \right)^2
\Bigl[ x \Bigr] \quad \bigl\{ y \bigr\}
```

- `\left...\right` escala automáticamente, pero puede añadir espacio extra:
  para fórmulas simples prefiere `\bigl...\bigr`.
- `\middle|` permite una barra que escala dentro de `\left...\right`.
- `\left.` y `\right.` permiten un delimitador invisible.
- `\mathbin`, `\mathrel`, `\mathop`, `\mathord`, `\mathopen`,
  `\mathclose`, `\mathpunct` ajustan la clasificación.
- `\operatorname{sen}` para operadores ad hoc; `\operatorname*` para
  límites debajo en display.
- `\bm{x}` requiere `bm`; `\boldsymbol{\beta}` viene con `amsmath`.
- `\DeclarePairedDelimiterX{\norm}[1]{\lVert}{\rVert}{#1}` permite
  delimitadores con argumento.
- `\prescript{14}{6}{C}` (mathtools) compone isótopos; `\smashoperator`
  y `\mathclap` reducen el ancho de límites.

## Espaciado

| Comando | Ancho |
|---|---|
| `\,` | fino |
| `\:` o `\>` | medio |
| `\;` | grueso |
| `\!` | negativo |
| `\quad` / `\qquad` | 1em / 2em |
| `\mspace{18mu}` | espacio explícito (amsmath) |

No uses espacios normales dentro de matemáticas: se ignoran. `\text{...}`
sí conserva espacios. `\mathstrut`, `\phantom`, `\hphantom`,
`\vphantom` y `\smash` ajustan altura y anchura sin mostrar contenido.

## Fracciones, raíces, integrales

```latex
\frac{a}{b} \dfrac{a}{b} \tfrac{a}{b} \cfrac{1}{1+\cfrac{1}{x}}
\binom{n}{k} \genfrac{(}{)}{0pt}{}{n}{k}
\sqrt[n]{x}
\sum_{i=0}^{n} x_i \int_0^\infty e^{-x}\,dx
\iint_D f(x,y)\,dA
\lim_{x\to 0} f(x)
\substack{i=0\\j=0}
\xrightarrow{f}
```

- `\dfrac` en línea para fracciones grandes; `\tfrac` para pequeñas.
- `\substack{i=0\\j=0}` para subíndices múltiples.
- `\xrightarrow{f}` (amsmath) para flechas con etiqueta.
- `\left. \frac{df}{dx} \right|_{x=0}` evalúa una expresión en un punto.
- `\underbrace{a+b}_{c}` y `\overbrace{x+y}^{z}` anotan partes.

## Texto dentro de matemáticas

```latex
\text{si } x>0, \quad \mbox{para todo } x
\operatorname{sen} x
```

`\text` sigue el tamaño y estilo actuales; `\mbox` no se adapta igual.
No metas texto en matemáticas sin `\text`/`\mathrm`/`\operatorname`.
Para prosa entre líneas de un `align`, usa `\intertext`.

## unicode-math (XeLaTeX/LuaLaTeX)

```latex
\usepackage{fontspec}
\usepackage{unicode-math}
\setmainfont{lmroman10-regular.otf}[
  BoldFont=lmroman10-bold.otf,
  ItalicFont=lmroman10-italic.otf,
  BoldItalicFont=lmroman10-bolditalic.otf,
]
\setmathfont{latinmodern-math.otf}
```

- `\setmainfont`/`\setmathfont` aceptan un nombre de familia o un archivo.
  Los nombres de familia (p. ej. `Latin Modern Roman`) dependen de que
  fontconfig los registre; los nombres de archivo `.otf` se resuelven vía
  kpathsea y funcionan en una instalación TeX Live estándar. Si usas
  nombres de familia y falla `The font ... cannot be found`, cambia al
  archivo o registra la fuente con fontconfig.
- Si pasas un archivo a `\setmainfont`, declara las demás formas
  (`BoldFont`, `ItalicFont`, `BoldItalicFont`): si faltan, `\textbf` y
  `\textit` avisan `Font shape ... undefined` y el PDF sale sin negrita ni
  cursiva.
- Reemplaza `amssymb`; no cargues ambos.
- Comandos: `\symbf` (negrita), `\symit`, `\symcal`, `\symbb`, `\symrm`.
- `\setmathfont` acepta opciones y rangos para mezclar fuentes.
- Algunos paquetes matemáticos clásicos no están adaptados: revisa el manual
  y compila un MWE antes de confiar.
- Puedes usar símbolos Unicode directamente (`α`, `≤`) si la fuente los tiene.

## Unidades con siunitx

```latex
\usepackage{siunitx}
\sisetup{output-decimal-marker={,}, group-separator={.}}
\qty{9.81}{m/s^2}        % moderno
\num{1.23e4}
\ang{45}
\qtyrange{10}{20}{kHz}
\qtyproduct{2 x 3 x 4}{m}
```

En tablas: `S[table-format=2.2]` alinea por la coma decimal. `\SI` es la
interfaz antigua; prefiere `\qty` y `\num`.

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

- `\theoremstyle{plain|definition|remark}` cambia el formato; debe ir
  antes del `\newtheorem` correspondiente.
- `\newtheorem*{nota}{Nota}` crea una versión sin numerar.
- `\begin{proof}` imprime “Demostración” y el símbolo QED; `\qedhere`
  lo mueve al final de una fórmula.
- `thmtools`: `\declaretheorem[name=Teorema,numberwithin=section]{teorema}`
  y `\listoftheorems` generan estilos y listas.

## Errores frecuentes

| Error | Causa | Arreglo |
|---|---|---|
| `Missing $ inserted` | `_`, `^`, `\frac` en texto | entorno matemático o `\text{}` |
| `Double subscript` | `x_1_2` | `x_{1,2}` o `x_{1_2}` |
| `Misplaced alignment tab` | `&` fuera de entorno | usa `align`/`tabular` |
| `Limit controls must follow a math operator` | `\limits` tras no-operador | `\sum\limits` o `\mathop{...}\limits` |
| `\eqno` / doble numeración | `align` dentro de `equation` | usa `split` |
| `Environment align undefined` | falta `amsmath` | `\usepackage{amsmath}` |
| `Extra alignment tab has been changed to \cr` | más `&` que columnas | ajusta el número de columnas |
| `Package amssymb Error` con unicode-math | incompatibilidad | quita `amssymb` |
| `Undefined control sequence \mathbb` | falta `amssymb` | cárgalo o usa unicode-math |

## Buenas prácticas

- Define macros semánticas (`\newcommand{\R}{\mathbb{R}}`) en un solo lugar.
- Evita `eqnarray` (espaciado roto y números duplicados).
- Un `align` por bloque lógico; no alinees todo el documento en un solo entorno.
- Usa `mathtools` para delimitadores y `siunitx` para unidades.
- Comprueba el PDF, no solo que compile: límites, delimitadores y saltos.
