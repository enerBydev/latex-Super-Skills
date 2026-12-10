# Contribuir

Gracias por querer mejorar latex-Super-Skills. Este proyecto trata el
conocimiento como código: toda fuente, referencia y skill tiene procedencia,
presupuesto y prueba.

## Entorno

```bash
git clone --recurse-submodules git@github.com:enerBydev/latex-Super-Skills.git
cd latex-Super-Skills
python3 -m pytest
```

Requisitos: Python ≥ 3.11, git y, opcionalmente, TeX Live + poppler para
indexar documentación local y compilar snippets.

## Flujo de ramas

`develop` es la integración; `staging` es QA temporal; `main` es producción.
Crea una rama de trabajo (`feature/*`, `fix/*`, `docs/*`, `ci/*`), abre el PR
contra `develop` con título Conventional Commits y deja que CI + PR Policy
decidan. Detalle completo en los docs públicos de branching.

```bash
git switch develop && git pull --ff-only
git switch -c feature/mi-cambio
```

## Cómo añadir una fuente

1. Agrega la entrada en `sources/registry.toml` con `id` único, `kind`
   (`official-doc`, `book`, `source`, `community`, `local`), `url`, `license`,
   `priority`, `update` y `tags`.
2. Ejecuta `python3 tools/kb.py validate`.
3. Si es descargable: `python3 tools/kb.py sync --source <id> && python3 tools/kb.py index`.
4. Si un libro es copyrighted: `packaging = "pointer-only"` y nunca su texto.
5. Cita la fuente desde la referencia correspondiente (`sources: [<id>]`).

## Cómo añadir o ampliar una skill

1. Identifica el dueño del tema en la tabla de `SKILL.md`; no dupliques.
2. Edita `skills/<nombre>/SKILL.md` (o crea una nueva y regístrala en
   `MANIFEST.toml` y en el router).
3. Respeta los presupuestos de contexto.
4. Ejecuta `python3 tools/kb.py audit` y `make test`.

## Cómo añadir una referencia

- Archivo `references/NN-tema.md` con frontmatter:

```yaml
---
id: ref-NN-tema
title: Título
sources: [id-registrado]
last_verified: 2026-12-10
license: CC-BY-4.0
---
```

- Contenido destilado, no copia: comandos, trampas, ejemplos mínimos y enlaces.
- Todo ejemplo de código de LaTeX debe ser compilable (añade su snippet en
  `evals/snippets/`).

## Pull requests

- Un cambio, una intención.
- `make pipeline` verde.
- Actualiza `CHANGELOG.md` y `docs/public/FILE-MANIFEST.md` si aplica.
- Los artefactos generados (`corpus/`, `index/`, `reports/`) no se commitean.
