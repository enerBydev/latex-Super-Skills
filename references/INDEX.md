# Índice de referencias

Verificado: 2026-12-13 · Fuente de verdad: cada archivo declara `sources:` y
`last_verified` en su frontmatter.

| Ref | Tema | Cárgala cuando… |
|---|---|---|
| [00](00-mapa.md) | Mapa | no sabes qué referencia necesitas |
| [01](01-nucleo-tex.md) | Núcleo TeX | tokens, catcodes, macros, motores |
| [02](02-latex2e.md) | LaTeX2e | estructura, clases, entornos, hooks |
| [03](03-latex3.md) | LaTeX3/expl3 | escribir paquetes modernos |
| [04](04-matematicas.md) | Matemáticas | fórmulas, amsmath, unidades |
| [05](05-tablas.md) | Tablas | tabular, booktabs, tabularray |
| [06](06-bibliografia.md) | Bibliografía | biblatex, biber, .bib |
| [07](07-graficos.md) | Gráficos | TikZ, pgfplots, figuras |
| [08](08-clases-plantillas.md) | Clases y plantillas | tesis, revistas, beamer |
| [09](09-depuracion.md) | Depuración | errores y logs |
| [10](10-tipografia-fuentes.md) | Tipografía | fuentes, codificación |
| [11](11-pdf-accesible.md) | PDF accesible | tagging, PDF/UA |
| [12](12-editorial-revistas.md) | Editorial | papers y envío |
| [13](13-comunidad-practica.md) | Comunidad | preguntar, aprender, contribuir |
| [14](14-beamer.md) | beamer | preparas diapositivas, overlays o temas |
| [15](15-tesis.md) | Tesis | portada, capítulos, bibliografía de tesis |
| [16](16-papers.md) | Papers | artículo de revista, envío, revisores |
| [17](17-glosario.md) | Glosario | necesitas un ID o término estable |

## Reglas

- Carga solo la referencia que la tarea necesita (máximo dos módulos de dominio).
- Si la referencia y el manual local discrepan, gana el manual local.
- Si falta un tema: `python3 tools/kb.py report "hueco: ..."`.
