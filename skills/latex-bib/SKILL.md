---
name: latex-bib
description: >
  Bibliografía en LaTeX: biblatex + biber, BibTeX clásico, archivos .bib,
  estilos, citas, ordenación y exportadores (JabRef, Zotero/Better BibTeX).
  Úsala para montar o arreglar citas y referencias.
  Use for LaTeX bibliography: biblatex, biber, BibTeX, .bib files, citation
  styles and reference managers.
version: 0.1.0
requires: [latex-super-skills]
related: [latex-core]
sources: [biblatex, biber, jabref, zotero, tex-se]
---

# latex-bib — Bibliografía

## Cuándo usar

- Configurar citas y lista de referencias.
- Migrar de BibTeX clásico a biblatex/biber.
- Corregir citas que no aparecen o bibliografía que no se genera.

## Configuración recomendada (biblatex + biber)

```latex
\usepackage[backend=biber, style=numeric-comp, sorting=nyt]{biblatex}
\addbibresource{referencias.bib}

\begin{document}
Cita clásica~\cite{knuth1984} y con autor~\textcite{lamport1994}.
\printbibliography
\end{document}
```

Compilación completa: `pdflatex`, `biber`, `pdflatex`, `pdflatex`
(o simplemente `latexmk -pdf`, que lo hace solo).

Entrada `.bib` mínima y limpia:

```bibtex
@book{knuth1984,
  author    = {Knuth, Donald E.},
  title     = {The {\TeX}book},
  publisher = {Addison-Wesley},
  year      = {1984},
  address   = {Reading, MA}
}
```

## Reglas de decisión

| Necesitas | Usa |
|---|---|
| Control moderno de estilos | `biblatex` + `biber` |
| Compatibilidad con revistas antiguas | `BibTeX` + `natbib` |
| Estilo de una revista | el `.bst` o el paquete oficial de la revista |
| Exportar desde Zotero | Better BibTeX con claves estables |
| Ordenar por apellido/año/título | `sorting=nyt` (biblatex) |

## Trampas frecuentes

- `backend=biber` y luego compilar con `bibtex`: la bibliografía sale vacía.
- Reutilizar el `.bbl` viejo: borra auxiliares (`latexmk -C` o `biber --cache`).
- Claves `.bib` duplicadas: biblatex avisa; el resultado es impredecible.
- Campos con `&` o `%` sin escapar: rompen el `.bib`.
- URLs largas: usa `\url{}` (biblatex lo maneja con `url=true`).
- Caracteres no ASCII en BibTeX clásico: usa `{\'a}` o cambia a biber/UTF-8.
- “I found no \citation commands”: no hay `\cite` o `\addbibresource` no apunta al archivo correcto.

## Referencias

- `references/06-bibliografia.md`
- `references/09-depuracion.md` (errores de biber)
- `references/12-editorial-revistas.md`
- Manual local: `texdoc biblatex`, `texdoc biber`.
