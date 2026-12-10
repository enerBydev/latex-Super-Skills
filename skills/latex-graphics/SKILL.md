---
name: latex-graphics
description: >
  Gráficos y figuras en LaTeX: graphicx, TikZ, pgfplots, subfiguras,
  PSTricks, Asymptote, SVG y exportación desde Inkscape. Úsala para dibujar,
  insertar o depurar figuras y diagramas.
  Use for LaTeX graphics: graphicx, TikZ, pgfplots, subfigures, PSTricks,
  Asymptote, SVG and Inkscape export.
version: 0.1.0
requires: [latex-super-skills]
related: [latex-math]
sources: [pgf-tikz, pstricks, asymptote, dvisvgm, texample, pgfplots-gallery]
---

# latex-graphics — Gráficos y figuras

## Cuándo usar

- Insertar imágenes, fotos o diagramas.
- Dibujar con TikZ o graficar datos con pgfplots.
- Subfiguras, leyendas, alineación, exportación desde otras herramientas.

## Recetas

```latex
\usepackage{graphicx}
\graphicspath{{figuras/}}

\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.8\linewidth]{diagrama.pdf}
  \caption{Diagrama generado con TikZ.}
  \label{fig:diagrama}
\end{figure}
```

```latex
\usepackage{tikz}
\usetikzlibrary{arrows.meta, positioning}
\begin{tikzpicture}[node distance=1.5cm, every node/.style={draw, rounded corners}]
  \node (a) {Entrada};
  \node (b) [right=of a] {Proceso};
  \node (c) [right=of b] {Salida};
  \draw[-{Stealth}] (a) -- (b);
  \draw[-{Stealth}] (b) -- (c);
\end{tikzpicture}
```

```latex
\usepackage{pgfplots}
\pgfplotsset{compat=1.18}
\begin{tikzpicture}
  \begin{axis}[xlabel={$x$}, ylabel={$y$}, grid=major, width=0.8\linewidth]
    \addplot[domain=0:6.28, samples=100, thick] {sin(deg(x))};
  \end{axis}
\end{tikzpicture}
```

## Reglas de decisión

| Necesitas | Usa |
|---|---|
| Imagen ya hecha | `graphicx` (`pdf`, `png`, `jpg` según motor) |
| Diagrama vectorial integrado | TikZ |
| Gráfica de datos | pgfplots |
| Diagrama de árbol/flujo | TikZ + `forest`/`positioning` |
| Figura desde Inkscape | exporta PDF/PDF+LaTeX o SVG con `dvisvgm` |
| PostScript heredado | PSTricks (solo con `latex`/`dvips`) |
| Dibujo programático | Asymptote o MetaPost |

## Trampas frecuentes

- `pdflatex` no acepta `.eps`: usa `epstopdf` o convierte a PDF.
- Rutas con espacios o acentos: prefiere nombres ASCII y `\graphicspath`.
- Figura gigante desbordada: limita `width=`/`height=` con `keepaspectratio`.
- `pgfplots` exige `compat` fijado; sin él cambian los ejes entre versiones.
- TikZ pesado: externaliza (`\usetikzlibrary{external}`) o compila aparte.
- Subfiguras: `subcaption` (moderno) en lugar de `subfigure`/`subfig` obsoletos.

## Referencias

- `references/07-graficos.md`
- `references/04-matematicas.md` (ejes y fórmulas)
- `references/09-depuracion.md` (errores de TikZ)
- Manual local: `texdoc pgfmanual`, `texdoc graphicx`, `texdoc pgfplots`.
