---
id: ref-06-bibliografia
title: Bibliografía y citas
sources: [biblatex, biber, jabref, zotero, tex-se]
last_verified: 2026-12-15
license: CC-BY-4.0
---

# 06 · Bibliografía y citas

## Dos pilas, una decisión

| Pila | Paquetes | Cuándo |
|---|---|---|
| Moderna | `biblatex` + `biber` | control de estilos, Unicode, campos ricos |
| Clásica | `BibTeX` + `natbib` | revistas que exigen `.bst` o `.bbl` |

No las mezcles en el mismo documento.

## biblatex + biber

```latex
\usepackage[backend=biber, style=authoryear, sorting=nyt,
            maxnames=3, giveninits=true, backref=true]{biblatex}
\addbibresource{referencias.bib}

\cite{x}        \parencite{x}     \textcite{x}
\footcite{x}    \autocite{x}      \nocite{*}
\printbibliography[heading=bibintoc, title={Referencias}]
```

Estilos comunes: `numeric-comp`, `authoryear-comp`, `alphabetic`,
`verbose`, `apa`, `mla`, `chicago`. Variantes `-comp` compactan autores
repetidos.

Opciones útiles:

- `sorting=nyt` (nombre, año, título), `sorting=none` (orden de cita).
- `maxbibnames`/`minbibnames`: elipsis de autores.
- `dashed=false`: no sustituye autores repetidos por raya.
- `doi=true, url=true, isbn=false`: qué campos se imprimen.
- `language=spanish` + `babel`: meses y “y” en las listas.
- `refsection=chapter` en tesis: bibliografía por capítulo.

Compilación:

```bash
pdflatex doc
biber doc
pdflatex doc
pdflatex doc
# o simplemente:
latexmk -pdf doc
```

## El archivo .bib

```bibtex
@book{knuth1984,
  author    = {Knuth, Donald E.},
  title     = {The {\TeX}book},
  publisher = {Addison-Wesley},
  year      = {1984},
  address   = {Reading, MA}
}

@book{lamport1994,
  author    = {Lamport, Leslie},
  title     = {LaTeX: A Document Preparation System},
  publisher = {Addison-Wesley},
  year      = {1994},
  address   = {Reading, MA}
}

@online{latexproject,
  author  = {{LaTeX Project}},
  title   = {LaTeX Project Documentation},
  url     = {https://www.latex-project.org/help/documentation/},
  urldate = {2026-12-10},
  year    = {2026}
}
```

Reglas de oro:

- Claves estables y legibles: `autorAñoPalabra`.
- Llaves dobles para preservar mayúsculas: `{The {\TeX}book}`.
- Nombres: `Apellido, Nombre and Apellido2, Nombre2`; `{Institución}` para corporativos.
- Escapa `&`, `%`, `_`, `#` en campos (`\&`, `\%`, `\_`, `\#`).
- Un `.bib` por proyecto, versionado en git.
- No edites a mano el `.bbl` generado.

## BibTeX clásico

```latex
\usepackage{natbib}
\bibliographystyle{plainnat}
\bibliography{referencias}

\citep{x}   \citet{x}   \citeauthor{x}   \citeyear{x}
```

Estilos: `plain`, `unsrt`, `alpha`, `abbrv`, `plainnat`, `apalike`, o el `.bst`
oficial de la revista.

## Gestores

- **JabRef**: .bib nativo, búsqueda por DOI, autoformas de clave, limpieza.
- **Zotero + Better BibTeX**: exportación automática, claves estables,
  citas mientras escribes.
- Flujo recomendado: gestor → `.bib` → biblatex; nunca dos fuentes de verdad.

## Envío a revistas

Muchas revistas rechazan biblatex o exigen su `.bst`/`.bbl`. Comprueba las
instrucciones del autor antes de montar la bibliografía. Si piden `.bbl`,
genéralo localmente y envíalo junto al `.tex`.

## Problemas típicos

| Mensaje | Causa | Arreglo |
|---|---|---|
| `Citation 'x' undefined` | clave inexistente o biber no ejecutado | revisa `.bib`; corre biber |
| `Please (re)run Biber` | `.bcf` desactualizado | `biber doc` o `latexmk` |
| `I found no \citation commands` | no hay `\cite` o el `.bib` no se añadió | añade `\addbibresource` |
| Bibliografía vacía | backend incorrecto | `backend=biber` + biber |
| `Biber error: ... version` | biber y biblatex desalineados | `tlmgr update --all` |
| Acentos rotos | entrada latin-1 con biber | UTF-8 |
| Entradas duplicadas | misma clave dos veces | deduplica el `.bib` |
| `\printbibliography` sin salida | `\nocite` ausente y nada citado | cita o `\nocite{*}` |

## No inventes comandos de cita

biblatex trae un conjunto cerrado: `\cite`, `\parencite`, `\textcite`,
`\footcite`, `\autocite`, `\nocite`, sus plurales (`\cites`,
`\parencites`…) y variantes documentadas como `\citeauthor`, `\citeyear`,
`\citetitle` o las formas con `*`. `\textparencite` **no existe**, aunque
parezca la combinación de `\textcite` y `\parencite`:

```latex
\documentclass{article}
\usepackage[backend=biber]{biblatex}
\begin{document}
\textparencite{x}
\end{document}
```

```text
./doc.tex:4: Undefined control sequence.
l.4 \textparencite
```

Si dudas, consulta el manual (`texdoc biblatex`) o comprueba con
`texdef -t latex -p biblatex \textparencite` (si tienes texdef): un comando
que no aparece no existe. No lo inventes: elige el más cercano de la lista
y compila.

## Verificación

```bash
latexmk -pdf doc.tex
biber --validate-datamodel referencias.bib  # opcional
```

Comprueba en el PDF: todas las citas resueltas, orden correcto, años,
páginas y DOI visibles.
