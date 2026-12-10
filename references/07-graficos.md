---
id: ref-07-graficos
title: Gráficos, figuras y diagramas
sources: [pgf-tikz, pstricks, asymptote, dvisvgm, texample, pgfplots-gallery, texlive-local]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# 07 · Gráficos, figuras y diagramas

## Imágenes con graphicx

```latex
\usepackage{graphicx}
\graphicspath{{figuras/}}
\includegraphics[width=0.8\linewidth, keepaspectratio]{x.pdf}
```

| Opción | Efecto |
|---|---|
| `width`, `height` | dimensiones (con `keepaspectratio`) |
| `scale` | factor multiplicativo (evítalo con texto) |
| `angle` | rotación |
| `trim=izq abajo der arriba, clip` | recorta |
| `page=N` | página N de un PDF multipágina |

Formatos por motor:

- **pdfLaTeX**: PDF, PNG, JPG. EPS requiere `epstopdf` (con `--shell-escape`) o conversión previa.
- **XeLaTeX/LuaLaTeX**: además toleran EPS según driver; conviene convertir igualmente.

## Figuras y subfiguras

```latex
\usepackage{subcaption}
\begin{figure}[htbp]
  \centering
  \begin{subfigure}{0.48\linewidth}
    \includegraphics[width=\linewidth]{a.pdf}
    \caption{Izquierda}
  \end{subfigure}\hfill
  \begin{subfigure}{0.48\linewidth}
    \includegraphics[width=\linewidth]{b.pdf}
    \caption{Derecha}
  \end{subfigure}
  \caption{Comparación.}\label{fig:comp}
\end{figure}
```

Alternativa con `minipage` para control fino; `\hfill` separa.

## TikZ

```latex
\usepackage{tikz}
\usetikzlibrary{arrows.meta, positioning, calc, shapes.geometric}

\begin{tikzpicture}[
  node distance=1.4cm,
  box/.style={draw, rounded corners, minimum width=2.2cm, align=center},
  arrow/.style={-{Stealth}, thick},
]
  \node[box] (in) {Entrada};
  \node[box, right=of in] (proc) {Proceso};
  \node[box, right=of proc] (out) {Salida};
  \draw[arrow] (in) -- (proc);
  \draw[arrow] (proc) -- (out);
\end{tikzpicture}
```

Conceptos: coordenadas `(x,y)`, `\node`, `\draw`, `\path`, `\fill`, estilos
`.style`, `scope` con transformaciones, `foreach` para repetición,
`\coordinate` para puntos, `calc` para `($(a)!.5!(b)$)`.

Librerías habituales: `positioning`, `arrows.meta`, `calc`, `shapes`,
`decorations`, `patterns`, `trees`, `matrix`, `external`.

## pgfplots

```latex
\usepackage{pgfplots}
\pgfplotsset{compat=1.18}
\begin{tikzpicture}
  \begin{axis}[
    xlabel={$x$}, ylabel={$f(x)$},
    grid=major, width=0.85\linewidth, height=6cm,
    legend pos=south east,
  ]
    \addplot[domain=0:2*pi, samples=200, thick, blue] {sin(deg(x))};
    \addplot[domain=0:2*pi, samples=200, thick, red, dashed] {cos(deg(x))};
    \legend{$\sin x$, $\cos x$}
  \end{axis}
\end{tikzpicture}
```

- `compat` fija la semántica; sin él cambian ejes entre versiones.
- Datos externos: `\addplot table[x=x,y=y] {datos.dat};`
- `log basis y=10`, `error bars`, `groupplots`, `\usepgfplotslibrary{...}`.
- Para calibrar: la galería oficial https://pgfplots.net.

## Otras herramientas

- **PSTricks**: PostScript puro; requiere `latex` + `dvips` (o `xelatex`), no `pdflatex`.
- **Asymptote**: dibujo programático; se compila aparte y se incluye el PDF.
- **MetaPost**: `mpost` produce figuras EPS/PDF.
- **Inkscape**: exporta “PDF + LaTeX” para que el texto use la fuente del documento; o SVG con el paquete `svg` (necesita Inkscape instalado).
- **dvisvgm**: convierte DVI/PDF a SVG (útil para web).
- **Diagramas**: `forest` (árboles), `tikz-cd` (diagramas conmutativos), `circuitikz`, `tcolorbox` (cajas).

## Rendimiento y externalización

```latex
\usetikzlibrary{external}
\tikzexternalize[prefix=build/]
```

Requiere `--shell-escape` y directorio de build. Alternativa robusta:
compilar cada figura como `standalone` independiente y `\includegraphics` del
PDF resultante.

```latex
\documentclass[tikz,border=2pt]{standalone}
\begin{document}
\begin{tikzpicture} ... \end{tikzpicture}
\end{document}
```

## Errores frecuentes

| Error | Causa | Arreglo |
|---|---|---|
| `File 'x.pdf' not found` | ruta o nombre | `\graphicspath`, revisa extensión |
| `Cannot determine size of graphic` | formato no soportado por el motor | convierte a PDF/PNG |
| `Unknown graphics extension: .eps` | pdfLaTeX | `epstopdf` o convierte |
| `No shape named 'x' known` | nodo inexistente o typo | define `\node (x)` antes |
| `Dimension too large` | coordenada enorme | escala unidades/datos |
| `pgfplots: compat` warnings | sin `compat` | fija la versión |
| TikZ lento | muchas figuras pesadas | externaliza |

## Diseño de figuras

- Vectorial siempre que puedas; 300 dpi si es raster.
- Tipografía coherente con el documento (misma familia y tamaño ~8-10 pt).
- Paletas seguras para daltonismo y legibles en blanco y negro.
- Ejes con etiquetas, unidades y rango justificado; sin “chartjunk”.
- Cada figura con `caption` autosuficiente y `label`.
