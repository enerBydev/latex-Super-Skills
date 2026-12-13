---
id: ref-16-papers
title: Artículos académicos y papers
sources: [ctan, latex-project-docs, biblatex, biber, overleaf-learn, tex-se]
last_verified: 2026-12-13
license: CC-BY-4.0
---

# 16 · Artículos académicos y papers

## La clase manda

| Destino | Clase | Opciones típicas |
|---|---|---|
| IEEE | `IEEEtran` | `journal`, `conference`, `10pt` |
| ACM | `acmart` | `sigconf`, `manuscript`, `review` |
| Elsevier | `elsarticle` | `preprint`, `5p`, `3p` |
| Springer | `sn-jnl` | `sn-mathphys`, `sn-basic` |
| APS | `revtex4-2` | `aps`, `prl`, `twocolumn` |
| LNCS | `llncs` | `10pt`, `twoside` |
| Genérico | `article` | `11pt`, `a4paper` |

- Descarga la clase del CTAN o de la editorial, no una copia vieja.
- No edites el `.cls`: usa el preámbulo y los ganchos documentados.
- Las clases de revista ya fijan márgenes y fuentes: añadir `geometry` puede
  romper o generar warnings.

## Metadatos

```latex
\title{Título corto y específico}
\author{A.~Autor\thanks{Universidad, \texttt{a@b.org}}}
\date{\today}
\begin{abstract}
  Problema, método, resultado y aportación en 150--250 palabras.
\end{abstract}
\noindent\textbf{Palabras clave:} LaTeX, reproducible research
```

- El título afirma el resultado, no describe el área.
- Afiliaciones completas y correo del autor de contacto.
- Abstract sin citas ni referencias cruzadas.
- En revisión ciega, anonimiza autores, agradecimientos y auto-citas.

## Estructura

1. Introducción: problema, hueco, contribución.
2. Trabajo relacionado: compara, no enumeres.
3. Método: notación consistente y diagrama si ayuda.
4. Experimentos: datos, baselines, métricas, ablación.
5. Discusión o limitaciones.
6. Conclusiones y trabajo futuro.
7. Apéndices y material suplementario.

- Declara la contribución al final de la introducción, en una lista corta.
- Una sección, una idea; párrafos cortos.
- Usa `\section`, `\subsection` y `\paragraph` con moderación.

## Figuras y tablas

```latex
\begin{table}[t]
  \centering
  \caption{Comparación de métodos.}
  \label{tab:resultados}
  \begin{tabular}{lrr}
    \toprule
    Método & Exactitud & Tiempo \\
    \midrule
    Base & 0.81 & 12\,s \\
    Propuesto & 0.87 & 15\,s \\
    \bottomrule
  \end{tabular}
\end{table}
```

- `\label` va después de `\caption`.
- Caption autosuficiente: qué se ve y qué significa.
- Vectorial (PDF) para gráficos; PNG 300--600 dpi para mapas de bits.
- Sin líneas verticales; `booktabs` para reglas horizontales.
- Tablas anchas: `tabularx` o `tabularray`; nunca `\resizebox` con texto.
- `\FloatBarrier` (placeins) si un flotante se escapa.

## Matemáticas

- `amsmath`/`mathtools`; `align` para varias líneas.
- Numera solo las ecuaciones que referenciarás.
- `\DeclareMathOperator` para operadores propios.
- Notación congruente entre secciones.
- `siunitx` para unidades: `\qty{9.81}{m/s^2}`.

## Citas y bibliografía

```latex
\usepackage[backend=biber,style=ieee]{biblatex}
\addbibresource{referencias.bib}
...
\cite{knuth1984}
\printbibliography
```

- Un solo sistema: `biblatex` o `natbib` + BibTeX.
- Claves estables (`autorAñoPalabra`), DOI y URL cuando existan.
- Cita la fuente original; evita citas de segunda mano.
- Comprueba que cada entrada del `.bib` aparece y que no hay duplicados.
- En revistas, respeta el estilo exigido (IEEE, APA, Vancouver…).

## Envío

- Lee la guía del autor: páginas, fuente, figuras, secciones obligatorias.
- PDF embebido, metadatos correctos y sin marcas de borrador.
- Nombres, orden y afiliaciones exactos; ORCID si lo piden.
- Material suplementario, código y datos con enlace persistente (DOI/Zenodo).
- Verifica el PDF final en un lector distinto al que compiló.
- Guarda el tag/commit del código que genera los resultados.

## Revisión y respuesta

- Responde a cada punto, incluso a los que no cambiaste.
- Estructura: agradecimiento breve, cambios por sección, puntos no aplicados.
- Cita página y línea de la nueva versión.
- No discutas con el revisor; aporta evidencia o aclara.
- Si un experimento no es viable, dilo y justifica.
- Prepara una versión marcada o un diff de LaTeX para la siguiente ronda.

## arXiv y difusión

- arXiv compila LaTeX si incluye todas las fuentes: `.tex`, `.bib` (o `.bbl`),
  figuras y clases.
- Comprime figuras y revisa el PDF que genera arXiv, no solo el local.
- Elige licencia antes de subir; `preprint` puede diferir de la versión aceptada.
- Enlaza la versión aceptada cuando sea posible.

## Errores típicos

| Síntoma | Causa | Arreglo |
|---|---|---|
| `Undefined citation` | `.bib` ausente o sin pasada | compila con bibliografía |
| `TeX capacity exceeded` | recursión o archivo enorme | revisa macros y divide |
| Figuras corridas | flotantes | `[t]`/`[htbp]` + `\FloatBarrier` |
| Overfull hbox | línea larga | `microtype`, `\sloppy`, reescribe |
| Rechazo por formato | clase o fuente incorrecta | usa la clase oficial |
| Página extra | `\maketitle` o `abstract` en clase de revista | sigue la plantilla |

## Checklist final

- [ ] Clase oficial y versión correcta.
- [ ] Abstract y contribución claros.
- [ ] Figuras y tablas legibles en blanco y negro.
- [ ] Bibliografía depurada y estilo correcto.
- [ ] PDF con fuentes embebidas y metadatos.
- [ ] Código y datos reproducibles enlazados.