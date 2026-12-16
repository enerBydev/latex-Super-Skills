---
name: latex-tables
description: >
  Tablas en LaTeX: tabular, booktabs, tabularray, longtable, multirow,
  multicolumn, columnas de ancho fijo y columnas S de siunitx. Úsala para
  diseñar, arreglar o estilizar tablas profesionales.
  Use for LaTeX tables: booktabs, tabularray, longtable, multirow, siunitx S
  columns and table layout.
version: 0.2.3
requires: [latex-super-skills]
related: [latex-math]
sources: [tabularray, siunitx, latex-companion, texlive-local, tex-se]
---

# latex-tables — Tablas

## Cuándo usar

- Tablas de resultados, comparativas, horarios, matrices de datos.
- Tablas que ocupan varias páginas o exceden el ancho.
- Números alineados por el decimal.

## Recetas

```latex
\usepackage{booktabs}
\usepackage{tabularray}
\usepackage{siunitx}
\UseTblrLibrary{siunitx}

% clásica, profesional
\begin{table}[htbp]
  \centering
  \caption{Resultados}
  \label{tab:resultados}
  \begin{tabular}{l S[table-format=2.2]}
    \toprule
    Método & {Tiempo (s)} \\
    \midrule
    A & 1.20 \\
    B & 12.05 \\
    \bottomrule
  \end{tabular}
\end{table}

% moderna: tabularray
\begin{table}[htbp]
  \centering
  \caption{Comparativa}
  \begin{tblr}{
    colspec = {l S[table-format=4.1] r},
    hlines, vlines,
  }
    Paquete & {Versión} & Uso \\
    booktabs & 1.6 & tablas \\
    tabularray & 2024.1 & tablas \\
  \end{tblr}
\end{table}
```

## Reglas de decisión

| Situación | Usa |
|---|---|
| Tabla corta y simple | `tabular` |
| Calidad editorial | `booktabs` (sin líneas verticales) |
| Estilo moderno, control fino, notas | `tabularray` |
| Varias páginas | `longtable` (o `tblr` con `long`) |
| Celdas combinadas | `\multirow`, `\multicolumn` |
| Números decimales | columna `S` de siunitx |
| Tabla ancha | `\small` + `tabularx`/`tblr` antes que `\resizebox` |

## Trampas frecuentes

- `\resizebox` sobre una tabla escala también la fuente: casi siempre es peor que rediseñar.
- `\hline` doble y líneas verticales son ruido visual: booktabs usa `\toprule`, `\midrule`, `\bottomrule`.
- Una columna `S` necesita la fila de cabecera entre llaves `{...}` si contiene texto.
- `longtable` no flota: no va dentro de `table` y repite la cabecera con `\endhead`.
- `\\` tras la última fila puede crear una fila vacía; sé consistente.
- `&` de más o de menos produce “Extra alignment tab” o “Misplaced \omit”.

## Referencias

- `references/05-tablas.md`
- `references/04-matematicas.md` (siunitx)
- `references/12-editorial-revistas.md` (tablas en papers)
- Manual local: `texdoc tabularray`, `texdoc booktabs`, `texdoc siunitx`.
