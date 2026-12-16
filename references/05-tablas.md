---
id: ref-05-tablas
title: Tablas profesionales
sources: [tabularray, siunitx, latex-companion, texlive-local, tex-se]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# 05 · Tablas

Los paquetes citados aquí tienen ID estable en el [glosario](17-glosario.md#paquetes):
`tex:pkg:booktabs`, `tex:pkg:tabularray`, `tex:pkg:siunitx`.

## tabular básico

```latex
\begin{tabular}{lcr}
  izquierda & centro & derecha \\
\end{tabular}
```

Especificadores:

| Col | Significado |
|---|---|
| `l` `c` `r` | ancho natural |
| `p{5cm}` | párrafo, ancho fijo |
| `m{5cm}` `b{5cm}` | centrado/abajo vertical (array) |
| `@{}` | elimina el espacio entre columnas |
| `*{3}{c}` | repite 3 columnas `c` |
| `|` | línea vertical (evítala en tablas profesionales) |
| `S` | siunitx, alinea decimales |

## booktabs: la estética editorial

```latex
\usepackage{booktabs}
\begin{tabular}{lrr}
  \toprule
  Paquete & Versión & Uso \\
  \midrule
  booktabs & 1.6 & tablas \\
  tabularray & 2024.1 & tablas \\
  \addlinespace
  total & & 2 \\
  \bottomrule
\end{tabular}
```

Reglas: sin líneas verticales, `\toprule`/`\midrule`/`\bottomrule`,
`\cmidrule(lr){2-3}` para rangos, `\addlinespace` para separar grupos.

## Celdas combinadas

```latex
\usepackage{multirow}
\begin{tabular}{|l|l|}
  \hline
  \multirow{2}{*}{A} & x \\
                     & y \\
  \hline
  \multicolumn{2}{c}{fila completa} \\
  \hline
\end{tabular}
```

`\multicolumn{n}{esp}{texto}` cambia el formato de esa fila; `\multirow{n}{ancho}{texto}`.

## Tablas anchas y de varias páginas

```latex
\usepackage{tabularx}
\begin{tabularx}{\linewidth}{lX}
  Nombre & Descripción que se ajusta al ancho \\
\end{tabularx}
```

```latex
\usepackage{longtable}
\begin{longtable}{lrr}
  \caption{Resultados por página}\label{tab:long}\\
  \toprule
  Método & Tiempo & Error \\
  \midrule
  \endfirsthead
  \toprule
  Método & Tiempo & Error \\
  \midrule
  \endhead
  \bottomrule
  \endfoot
  A & 1.2 & 0.01 \\
  B & 2.4 & 0.02 \\
\end{longtable}
```

`longtable` no es un flotante: no va dentro de `table`; su `\caption` va dentro.
Alternativas: `xltabular` (ancho fijo + multipágina) y `tblr` con `long`.

## tabularray: el estándar moderno

```latex
\usepackage{tabularray}
\usepackage{siunitx}
\UseTblrLibrary{siunitx}
\begin{tblr}{
  colspec = {l S[table-format=4.1]},
  hlines, vlines,
  row{1} = {font=\bfseries},
  cell{2}{1} = {c},
}
  Paquete & {Versión} \\
  booktabs & 1.6 \\
  tabularray & 2024.1 \\
\end{tblr}
```

Ventajas: estilos por fila/columna/celda, `long`, `talltblr` (notas al pie),
`\SetTblrInner`, `\SetTblrOuter`, `remark{...}`. Sintaxis más moderna que
`tabular`; requiere LaTeX reciente.

## Números con siunitx

```latex
\usepackage{siunitx}
\begin{tabular}{lS[table-format=3.2]S[table-format=2.1]}
  Método & {Tiempo (s)} & {Error} \\
  A & 12.05 & 0.3 \\
  B & 1.20 & 1.5 \\
\end{tabular}
```

- La cabecera con texto va entre llaves `{...}`.
- `table-format=3.2`: 3 dígitos enteros, 2 decimales.
- `round-mode=places, round-precision=2` para redondear.
- `table-alignment-mode=marker` si hay notación científica.

## Flotantes y pies de tabla

```latex
\begin{table}[htbp]
  \centering
  \caption{Resumen}\label{tab:resumen}
  \begin{tabular}{...}
  ...
\end{table}
```

- En tablas el `\caption` va **arriba** por convención editorial.
- `\FloatBarrier` (placeins) o `[H]` (float) para forzar posición.
- `threeparttable` para notas al pie dentro de la tabla.
- `caption`/`subcaption` para estilos y subtablas.

## Ancho, orientación y color

- Prefiere `\small` + rediseño a `\resizebox` (escala la fuente y desafía las métricas).
- `tabular*{\linewidth}{@{\extracolsep{\fill}}...}` reparte el ancho.
- `pdflscape` para páginas horizontales; `sidewaystable` (rotating).
- `colortbl` o `xcolor` con `[table]`: `\rowcolor{gray!20}`.

## Errores frecuentes

| Error | Causa | Arreglo |
|---|---|---|
| `Extra alignment tab` | `&` de más | revisa el número de columnas |
| `Misplaced \noalign` | `\toprule` tras algo que no es fila | ponlo al inicio de la tabla |
| `Undefined control sequence \toprule` | booktabs no cargado | `\usepackage{booktabs}` |
| `Illegal pream-token` | columna desconocida | revisa `p{...}` / `S` con siunitx |
| `Package longtable Error` | `longtable` dentro de `table` | quita el flotante |
| Fila que desborda | contenido más ancho | `p{}`/`X`/`tblr` con `width` |

## Diseño

- Menos tinta: sin rejillas completas; el ojo sigue las filas.
- Unidades en la cabecera, no repetidas por celda.
- Misma precisión decimal en toda la columna.
- Caption autosuficiente: la tabla debe entenderse sin el texto.
