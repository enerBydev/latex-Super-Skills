---
id: ref-12-editorial-revistas
title: Producción editorial y envío a revistas
sources: [overleaf-learn, ctan, tugboat, latex-project-docs, guide-to-latex]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# 12 · Editorial y revistas

## Flujo de un paper

```text
plantilla oficial → esquema → redacción → figuras → bibliografía
→ compilación limpia → envío → revisión → camera-ready → arXiv
```

## Elegir el formato

1. Descarga la clase oficial de la revista (IEEEtran, acmart, elsarticle,
   revtex4-2, sn-jnl, aastex, mnras).
2. No modifiques la clase: personaliza el preámbulo o usa sus opciones.
3. Fija el motor que indica la plantilla (casi siempre `pdflatex`).
4. Comprueba límite de páginas y figuras **desde el principio**: cambia el
   diseño tarde es caro.

## Estructura estándar

- Título, autores, afiliaciones, correo, ORCID.
- Abstract (150–250 palabras) y palabras clave.
- Introducción con el problema y contribuciones.
- Trabajo relacionado.
- Método / marco teórico.
- Resultados y discusión.
- Conclusiones y trabajo futuro.
- Agradecimientos, financiación, disponibilidad de datos.
- Referencias, apéndices y material suplementario.

Escribe el abstract al final; la introducción al principio y al final.

## Mecánica LaTeX útil

```latex
\usepackage{cleveref}     % \cref
\usepackage{siunitx}      % unidades
\usepackage{booktabs}     % tablas
\usepackage{subcaption}   % subfiguras
\usepackage{lineno}
\linenumbers              % envío con líneas numeradas
\usepackage{todonotes}    % \todo{...} (borrar antes de enviar)
\usepackage{algorithm2e}
\usepackage{listings}     % o minted (shell-escape)
```

- `\newcommand{\method}{\textsc{METHOD}}` para nombres consistentes.
- `\includeonly{seccion3}` acelera la compilación.
- Un archivo por sección con `\input`.
- `latexdiff antiguo.tex nuevo.tex > diff.tex` para revisiones.
- `changes` o `todonotes` para marcar cambios durante la revisión.

## Anonimización (doble ciego)

- Quita autores, afiliaciones, agradecimientos y enlaces a repos propios.
- Cita tu trabajo en tercera persona (“los autores propusieron…”).
- Cuidado con metadatos de PDF (`pdfauthor`, `pdftitle`): también revelan.
- No rompas la plantilla para ocultar: usa las opciones `anonymous` de la clase.

## Checklist de envío

- [ ] Compila en una copia limpia (`git clone` + `latexmk`).
- [ ] Clase oficial y opciones correctas.
- [ ] Límite de páginas respetado, incluidas referencias.
- [ ] Sin `\todo`, comentarios TODO ni texto de relleno.
- [ ] Todas las citas resueltas; sin `[?]`.
- [ ] Figuras vectoriales o ≥300 dpi; fuentes embebidas.
- [ ] Tablas legibles en blanco y negro.
- [ ] Números y unidades consistentes (`siunitx`).
- [ ] Etiquetas y referencias cruzadas correctas.
- [ ] Metadatos del PDF correctos y sin fugas en doble ciego.
- [ ] Autorías, ORCID, financiación y disponibilidad de datos.
- [ ] Cover letter / highlights / graphical abstract si aplica.

## Camera-ready

- Incorpora la respuesta a revisores y el nuevo material con `latexdiff`.
- Respeta el estilo final, el DOI y el copyright.
- Añade financiación, acknowledgments y datos de contacto.
- Verifica fuentes embebidas y PDF/A si lo exige el editor.

## arXiv

- Sube el `.tex` completo con figuras y `.bbl` (no `.bib` si la clase lo pide).
- Elige licencia, categoría principal y secundarias.
- Revisa el PDF generado por arXiv, no solo el local.
- Puedes mantener una versión “preprint” limpia del `\linenumbers` y `todonotes`.

## Errores editoriales frecuentes

| Problema | Causa | Arreglo |
|---|---|---|
| Páginas de más | figuras grandes, tablas anchas | `\small`, rediseño, apéndice |
| `[?]` en referencias | bibliografía no compilada | `latexmk` completo |
| Autor visible en doble ciego | metadatos/cita propia | `\hypersetup{pdfauthor={}}` y tercera persona |
| Figura perdida | ruta absoluta | rutas relativas + `\graphicspath` |
| Fuente sustituida | no disponible en la plataforma | usa las fuentes de la plantilla |
| Rechazo por formato | clase modificada | restaura la plantilla oficial |

## Buenas prácticas de escritura

- Una idea por párrafo; enuncia primero, justifica después.
- Notación matemática consistente y definida una sola vez.
- Cada figura/tabla debe citarse en el texto y aportar algo.
- Escribe en voz activa y evita “obviously”, “clearly”.
- Compila con frecuencia: no dejes 200 líneas sin probar.
