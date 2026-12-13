---
id: ref-00-mapa
title: Mapa de la base de conocimiento
sources: [latex-project-docs, ctan, texlive-local]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# 00 · Mapa de la base de conocimiento

## Qué es esto

Un conjunto de referencias destiladas del ecosistema TeX/LaTeX, pensadas para
que un agente cargue solo lo necesario. No sustituyen a los manuales: los
resumen, los ordenan y apuntan a la fuente.

## Índice

| Referencia | Cuándo cargarla |
|---|---|
| `01-nucleo-tex.md` | Entender tokens, catcodes, macros, cajas, motores |
| `02-latex2e.md` | Estructura, clases, paquetes, entornos, hooks |
| `03-latex3.md` | expl3, escribir paquetes modernos |
| `04-matematicas.md` | Fórmulas, amsmath, unicode-math, unidades |
| `05-tablas.md` | tabular, booktabs, tabularray, longtable |
| `06-bibliografia.md` | biblatex, biber, BibTeX, .bib |
| `07-graficos.md` | TikZ, pgfplots, imágenes, figuras |
| `08-clases-plantillas.md` | Clases, tesis, revistas, beamer |
| `09-depuracion.md` | Errores, log, overfull, MWE |
| `10-tipografia-fuentes.md` | Fuentes, codificación, microtype |
| `11-pdf-accesible.md` | PDF/UA, tagging, metadatos |
| `12-editorial-revistas.md` | Papers, sumisión, camera-ready |
| `13-comunidad-practica.md` | Cómo preguntar, aprender y contribuir |
| `17-glosario.md` | Términos, paquetes y errores con ID estable |

## Jerarquía de verdad

1. Documentación local instalada (`texdoc`, `TEXMFDOCDIR`): coincide con tu
   compilador y tus paquetes.
2. Sitio oficial del proyecto y manual en CTAN.
3. Estas referencias (instantánea fechada).
4. Libros.
5. Comunidad (TeX.SE, foros): excelente para casos concretos, pero verifica
   la versión.

## Convenciones

- `doc-id` en la KB = `id` del registry cuando es una fuente remota, o
  `texlive-local/<ruta>` cuando es documentación local.
- Toda referencia declara `sources:` (IDs del registry), `license` y
  `last_verified`.
- Los ejemplos son documentos completos salvo que se indique “fragmento”.
- Los comandos van en `\texttt` o bloques `latex`; las rutas, en `code`.

## Cómo mantenerla viva

```bash
python3 tools/kb.py status          # frescura y deriva
python3 tools/kb.py sync --local    # indexar TeX Live instalado
python3 tools/kb.py index
python3 tools/kb.py eval            # recall@k / MRR
python3 tools/kb.py audit           # presupuestos, procedencia, enlaces
python3 tools/kb.py report "falta X" # hueco → inbox/
```

Si una referencia está desactualizada, `status` lo muestra y el flujo de
refresh abre un PR con el diff de fuentes.
