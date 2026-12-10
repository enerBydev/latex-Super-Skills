---
id: ref-11-pdf-accesible
title: PDF accesible y etiquetado
sources: [latex-project-docs, hyperref, qpdf, poppler]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# 11 · PDF accesible

## Por qué

Un PDF sin estructura es una imagen de texto para lectores de pantalla.
Instituciones, revistas y administraciones exigen PDF/UA o PDF/A cada vez más.
El LaTeX Project lleva años añadiendo etiquetado (tagging) automático.

## Documento etiquetado

```latex
\DocumentMetadata{
  lang=es,
  pdfversion=1.7,
  tagging=on,
  pdfstandard=UA-1,        % o A-2b según el destino
  testphase={phase-III,math,table,title},
}
\documentclass{article}
```

- `\DocumentMetadata` va **antes** de `\documentclass`.
- `lang`: idioma principal (afecta a guiones y a la etiqueta del PDF).
- `tagging=on`: activa el etiquetado.
- `testphase`: módulos experimentales según versión; no los actives sin probar.
- `pdfstandard=UA-1` o `A-2b`: declara la conformidad objetivo.

Para control fino existe `tagpdf` (`\tagpdfsetup{...}`, `\tagstructbegin`, ...),
pero solo debería usarlo quien sabe lo que hace.

## Metadatos con hyperref

```latex
\usepackage[hidelinks,bookmarksdepth=3]{hyperref}
\hypersetup{
  pdftitle={Título del documento},
  pdfauthor={Nombre},
  pdfsubject={Tema},
  pdfkeywords={LaTeX, accesibilidad},
  pdfcreator={latex-Super-Skills},
  pdfproducer={TeX Live},
}
```

- El título y el idioma son requisitos básicos de accesibilidad.
- `hidelinks` mantiene el diseño; los enlaces siguen siendo navegables.
- `\texorpdfstring{$x$}{x}` evita errores de caracteres en marcadores.

## Estructura

- Usa `\section`, `\subsection`: generan estructura y marcadores.
- Una sola `\title`, un `\author`, un `\maketitle`.
- Figuras con `caption` y texto alternativo:
  `\includegraphics[alt={Diagrama del flujo de datos}]{flujo.pdf}`.
- Tablas con `caption` y cabecera identificable; evita tablas como maquetación.
- Listas con `itemize`/`enumerate`, no guiones manuales.
- Enlaces con texto significativo: `\href{url}{documentación oficial}`.

## Matemáticas

- El etiquetado de matemáticas está en desarrollo (`testphase math`).
- Acompaña fórmulas complejas con una descripción textual.
- No insertes matemáticas como imagen sin alt.
- `\texorpdfstring` para títulos con fórmulas.

## Contraste y color

- Contraste mínimo 4.5:1 para texto normal, 3:1 para grande.
- No comuniques información solo con color (usa etiquetas o iconos).
- Los enlaces con color y subrayado o `hidelinks` bien elegidos.

## Verificación

```bash
pdfinfo doc.pdf            # título, autor, idioma, etiquetas
pdffonts doc.pdf           # fuentes embebidas
pdftotext -layout doc.pdf - # orden de lectura aproximado
qpdf --check doc.pdf       # integridad
qpdf --qdf --object-streams=disable doc.pdf doc-qdf.pdf
mutool show doc-qdf.pdf StructTreeRoot  # inspección de estructura
```

Validadores específicos: veraPDF (PDF/UA y PDF/A), PAC 2024 (Windows),
Adobe Acrobat Pro (comprobación completa). Ninguno sustituye a probar con un
lector de pantalla real.

## Fallos típicos

| Síntoma | Causa | Arreglo |
|---|---|---|
| PDF sin etiquetas | tagging no activado | `\DocumentMetadata{tagging=on,...}` |
| “Missing title” | sin `pdftitle` | `\hypersetup{pdftitle=...}` |
| “Missing language” | sin `lang` | `lang=es` en DocumentMetadata |
| Figura sin alt | imagen decorativa o sin texto | `alt={...}` o márcala como artefacto |
| Orden de lectura raro | columnas/flotantes | simplifica el diseño |
| Tabla sin cabecera | tabla de maquetación | usa `tabular` con caption |
| Contraste bajo | color | cambia la paleta |

## PDF/A

Si el destino exige PDF/A (archivado), añade `pdfstandard=A-2b` y verifica
fuentes embebidas, metadatos y que no haya transparencias no permitidas.
Puedes validar después con veraPDF.

## Nota de madurez

El tagging de LaTeX avanza con cada release: prueba con la versión que usarás en
producción, conserva el MWE y no confíes en “compila = accesible”.
