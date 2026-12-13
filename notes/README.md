# Notas destiladas

`notes/` es la sala de espera de `references/`: aquí se escribe y revisa una
nota antes de publicarla. Una nota no se promueve por existir; solo pasa a
`references/` si supera todas las validaciones, incluida la compilación real de
sus bloques de código LaTeX.

## Formato

Una nota es Markdown con el frontmatter de una referencia más dos campos de
trabajo: `status` y, opcionalmente, `target`.

````markdown
---
id: ref-14-nuevo-tema
title: Tema nuevo
status: reviewed
sources: [latex-project-docs, ctan]
license: CC-BY-4.0
last_verified: 2026-12-13
target: 14-nuevo-tema.md
---

# Tema nuevo

Contenido destilado, con ejemplos compilables si hace falta:

```latex
\begin{equation}
  E = mc^2
\end{equation}
```
````

- `status`: `draft`, `reviewed` o `promoted`. Solo `reviewed` se promueve.
- `target`: nombre en `references/`; por defecto, el nombre del archivo. Debe
  cumplir `NN-slug.md` (por ejemplo `14-nuevo-tema.md`) y no existir ya.
- `id`, `title`, `sources`, `license` y `last_verified` son obligatorios.

## Comandos

```bash
python3 tools/kb.py notes list
python3 tools/kb.py notes review notes/14-nuevo-tema.md
python3 tools/kb.py notes promote notes/14-nuevo-tema.md --dry-run
python3 tools/kb.py notes promote notes/14-nuevo-tema.md
```

`review` no escribe nada. `promote` vuelve a revisar y solo entonces escribe:
no hay forma de saltarse la revisión. `--dry-run` muestra el resultado sin
tocar `references/`. Todos aceptan `--json`.

## Validaciones

| Comprobación | Regla |
|---|---|
| Frontmatter | bloque `--- ... ---` con los campos obligatorios |
| `id` | kebab-case y sin duplicar un id ya presente en `references/` |
| `sources` | cada id existe en `sources/registry.toml` |
| `license` | no vacía |
| `last_verified` | fecha `YYYY-MM-DD`, real y no futura |
| `target` | `NN-slug.md`, libre y sin salir de `references/` |
| Presupuesto | ≤ `budgets.reference_tokens` de `kb.toml` |
| Contenido | título `#`, cuerpo no trivial y sin `TODO`/`FIXME`/`XXX` |
| Snippets | cada bloque `latex`/`tex` compila con un motor local |

## Snippets

Los bloques cercados con ```latex o ```tex se compilan de verdad:

- Si el bloque contiene `\documentclass`, se compila tal cual.
- Si es un fragmento, se envuelve en un documento `article` mínimo. Los
  paquetes que use el fragmento deben ir dentro del propio bloque (o escribir
  el documento completo).
- El motor se elige con `--engine`, la variable `LATEXKB_TEX_ENGINE` o el
  primero disponible en el `PATH` (`pdflatex`, `lualatex`, `xelatex`,
  `tectonic`).
- Si hay snippets y no hay motor, la revisión falla: no se promueve a ciegas.

## Promoción

`promote` escribe `references/<target>` con el frontmatter canónico de una
referencia: conserva `id`, `title`, `sources`, `last_verified`, `license` y el
resto de metadatos útiles, elimina `status` y `target`, y añade
`promoted_from: notes/<archivo>.md` como procedencia. El cuerpo se copia tal
cual.

Después de promover, archiva o borra la nota: volver a promoverla falla porque
el destino ya existe.

## Contenido de ejemplo

Este directorio no guarda notas de ejemplo fijas: la suite crea notas buenas y
malas en directorios temporales (`tests/test_notes.py`) y las limpia sola. Una
nota real se escribe cuando hay material que destilar.
