# latex-Super-Skills

Super Skill de LaTeX universal, viva y auto-actualizable para agentes de IA
(OpenCode, Claude Code, Codex, Gemini CLI, Cursor, Copilot, agentes Desktop y
Cloud), con una base de conocimiento local-first y un pipeline de verificación
ejecutable: **Monitorear · Medir · Trazar · Observar · Testear**.

> Estado: **v0.3.1****. Router + 9 módulos de dominio, 18 referencias,
> CLI `latexkb` sin dependencias, índice FTS5, servidor MCP y CI completo.

[![CI](https://github.com/enerBydev/latex-Super-Skills/actions/workflows/ci.yml/badge.svg)](https://github.com/enerBydev/latex-Super-Skills/actions/workflows/ci.yml)
[![CodeQL](https://github.com/enerBydev/latex-Super-Skills/actions/workflows/codeql.yml/badge.svg)](https://github.com/enerBydev/latex-Super-Skills/actions/workflows/codeql.yml)

## Ramas y CI/CD

- `main`: producción estable.
- `develop`: integración; todo el trabajo nuevo aterriza aquí primero.
- `staging`: QA temporal de candidatos a release.

Los PRs llevan título Conventional Commits y pasan por **PR Policy** (rama + título).
CI corre en las tres ramas con matriz Python 3.11/3.12, pipeline de conocimiento,
shellcheck, compilación real de snippets con TeX Live, smoke test del instalador y
lint de workflows. Detalle: [`docs/public/branching.md`](https://github.com/enerBydev/latex-Super-Skills-docs).

## Qué incluye

| Pieza | Cobertura |
|---|---|
| `SKILL.md` | Router: decide qué skill y qué referencia cargar |
| `skills/latex-core` | Fundamentos, clases, paquetes, estructura de documentos |
| `skills/latex-math` | Matemáticas, amsmath/mathtools, alineación, unicode-math |
| `skills/latex-tables` | booktabs, tabularray, longtable, multirow, siunitx |
| `skills/latex-bib` | biblatex/biber, estilos, exportadores, citas |
| `skills/latex-graphics` | TikZ, pgfplots, PSTricks, Asymptote, figuras |
| `skills/latex-debug` | Logs, errores, overfull/underfull, fuentes, biber |
| `skills/latex-beamer` | Presentaciones, overlays, temas |
| `skills/latex-thesis` | Tesis: preliminares, capítulos, defensa |
| `skills/latex-paper` | Artículos, envío, revisión, camera-ready |
| `references/` | 18 dominios destilados con procedencia, licencia y fecha |
| `tools/kb.py` | CLI: validate, sync, index, search, get, cite, status, metrics, trace, usage, doctor, audit, eval, report, pipeline |
| `tools/mcp_server.py` | MCP stdio: tools (`kb_search`, `kb_get`, `kb_status`, `kb_cite`), resources (`kb://status`, `kb://sources`, `kb://documents`) y prompts (`kb_answer`, `kb_explain`, `kb_troubleshoot`, `kb_compare`, `kb_cite`) |
| `adapters/` | Puntos de entrada por agente |

## Requisitos

- Python ≥ 3.11 (probado con 3.12).
- git.
- Opcional: TeX Live/MiKTeX para indexar documentación local y compilar snippets.
- Opcional: `pdftotext` (poppler) para normalizar PDFs.
- Opcional: `tesseract` + `pdftoppm` (poppler) para OCR de PDFs escaneados.

### OCR de PDFs escaneados (opcional)

Si un PDF no tiene capa de texto, la indexación puede aplicar OCR con
`tesseract`. Está desactivado por defecto y solo se intenta cuando
`pdftotext` no devuelve texto; se configura en `kb.toml`:

```toml
[ocr]
enabled = true
languages = "eng+spa"   # idiomas instalados de tesseract (tesseract --list-langs)
max_pages = 20         # páginas máximas por documento
dpi = 200              # resolución de renderizado con pdftoppm
timeout_seconds = 120  # límite para el render y para cada página
```

Si falta `tesseract` o `pdftoppm`, o se excede el tiempo límite, el documento
se reporta como error de indexación sin tumbar el resto del índice.

## Quickstart

```bash
# 1. Estado del conocimiento y del entorno
python3 tools/kb.py status
python3 tools/kb.py doctor

# 2. Indexar la documentación local de TeX Live (si está instalada)
python3 tools/kb.py sync --local
python3 tools/kb.py index

# 3. Consultar
python3 tools/kb.py search "tabularray longtable"
python3 tools/kb.py get latex2e-usrguide --section "class options"
python3 tools/kb.py cite latex2e-usrguide

# 4. Verificación completa (los cinco pilares)
make pipeline
```

## Embeddings híbridos (opcional)

FTS5 es el motor por defecto y no cambia: los embeddings son una mejora
opcional que se activa de forma explícita. Sin backend instalado, `latexkb`
avisa y sigue usando FTS5.

```bash
# 1. Backend en un entorno aislado (nunca en el Python del sistema)
python3 -m venv /tmp/embeddings-venv
/tmp/embeddings-venv/bin/pip install fastembed

# 2. Activar en kb.toml
# [embeddings]
# enabled = true
# backend = "fastembed"
# model = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# 3. Vectorizar e indexar
PYTHONPATH=tools /tmp/embeddings-venv/bin/python tools/kb.py index --embeddings

# 4. Buscar en modo híbrido (FTS5 + vectores, fusión RRF)
PYTHONPATH=tools /tmp/embeddings-venv/bin/python tools/kb.py search "tabularray longtable" --hybrid

# 5. Benchmark antes/después sobre el golden set
PYTHONPATH=tools /tmp/embeddings-venv/bin/python tools/kb.py benchmark --json
```

El benchmark reporta recall@k, MRR, latencia media/p95 y el coste de indexado
(chunks vectorizados, segundos y chunks/s). Los vectores se guardan en la tabla
`chunk_embeddings` del mismo SQLite; `latexkb audit` y `validate` no dependen
de ellos.

Las fuentes con `fetch = "git"` se clonan en modo superficial (`--depth 1`,
una sola rama, sin tags) y solo se copia su documentación indexable (`*.pdf`,
`*.tex`, `*.md`, `*.txt`) a `corpus/raw/<id>/`; el HTML de la página del
repositorio nunca se indexa. El lock guarda el commit (`git_commit`) y
`sync --check` compara el HEAD remoto con `git ls-remote` sin escribir nada.

`fetch = "manual"` no hace ninguna petición de red: `sync` lo omite con un
detalle claro (los libros y las fuentes que se descargan a mano). `fetch = "api"`
tampoco descarga HTML: mientras no exista un cliente de API se reporta como
`unsupported` con su detalle, y el contenido se adquiere a mano. `--limit 0`
significa sin tope tanto en `sync` (local/git) como en `index`.

## Instalación en agentes

```bash
bash scripts/install.sh --target all --dest "$HOME"          # detecta agentes
bash scripts/install.sh --target claude --dest /tmp/agents   # uno concreto
bash scripts/install.sh --list
```

Targets: `claude`, `opencode`, `codex`, `gemini`, `cursor`, `copilot`.
El instalador registra una sola skill (`latex-super-skills`, el router). Los
módulos de `skills/` se cargan leyendo `skills/<nombre>/SKILL.md` con la
herramienta de archivos del agente, no con la herramienta de skills. El
instalador es idempotente: hace backup de lo previo y no duplica enlaces.

## Empaquetado de release

`make package` construye un tarball reproducible en `dist/` (nombre y versión
desde `MANIFEST.toml` y `VERSION`), escribe su SHA256 y falla si dos builds
consecutivos no coinciden byte a byte.

```bash
make package
VERSION=$(cat VERSION)
cd dist
sha256sum -c latex-super-skills-$VERSION.tar.gz.sha256
tar -xzf latex-super-skills-$VERSION.tar.gz
cd latex-super-skills-$VERSION
bash scripts/install.sh --target claude --dest "$HOME"
```

El tarball no incluye `corpus/`, `index/`, `reports/`, `.kb/`, `dist/`, `.git`
ni los submódulos `docs/public` y `docs/internal`: sus URLs quedan documentadas
en el manifiesto embebido `RELEASE-MANIFEST.json`. Para la documentación,
inicializa los submódulos desde un clon (`git submodule update --init`) o
clónalos dentro de `docs/`. La fecha de los miembros se fija con
`SOURCE_DATE_EPOCH` (por defecto 0), de modo que dos builds del mismo árbol
producen el mismo SHA256.

## Estructura

```text
SKILL.md              router
skills/               9 módulos de dominio (se leen como archivos)
references/           conocimiento destilado + INDEX.md
sources/              registry.toml + sources.lock.json
tools/                CLI latexkb + servidor MCP
tests/                suite pytest
evals/                golden set + snippets compilables
adapters/             entrypoints por agente
scripts/              install.sh + pipeline.sh
docs/public           submódulo público (arquitectura, guías, referencia)
docs/internal         submódulo privado (ADRs, runbooks, métricas, seguridad)
```

## Los cinco pilares

| Pilar | Comando |
|---|---|
| Monitorear | `python3 tools/kb.py status` |
| Medir | `python3 tools/kb.py metrics` · `python3 tools/kb.py eval` |
| Trazar | `python3 tools/kb.py trace --last 20` · `python3 tools/kb.py usage` |
| Observar | `python3 tools/kb.py doctor` · `python3 tools/kb.py audit` |
| Testear | `pytest` · `pytest -m compile` · `bash scripts/pipeline.sh` |

## Métricas de uso por agente

Cada comando de `latexkb` anexa un evento JSONL a `.kb/events.jsonl` (local,
ignorado por git). La etiqueta de agente se toma de `LATEXKB_AGENT`:

```bash
export LATEXKB_AGENT="opencode/refactor-tables"   # rol o agente, no una persona
python3 tools/kb.py search "tabularray"
python3 tools/kb.py usage                        # resumen por agente y comando
python3 tools/kb.py usage --since 7d --view time
python3 tools/kb.py usage --agent opencode-refactor-tables --view empty --json
python3 tools/kb.py usage --command search --view documents
```

Normalización: minúsculas, solo `[a-z0-9._-]`, separadores colapsados a `-`
y corte a 64 caracteres. Los valores con `@` (emails) se descartan como
`unknown`; las rutas absolutas se reducen a su último componente. Usa un
identificador de agente o rol, nunca un nombre personal.

Qué se registra: agente, comando, estado, duración, número de resultados,
documentos recuperados y chunks. Qué **no** se registra: texto de la consulta,
contenido de documentos, IDs de documentos, mensajes libres ni argumentos
sensibles (`query`, `doc_id`, `message`, rutas…).

Datos antiguos: los eventos previos sin `agent` se agrupan como `unknown`; las
búsquedas previas sin conteo de resultados se reportan como `unmeasured`, no
como vacías. `trace` sigue mostrando eventos crudos por compatibilidad; usa
`usage` para la vista agregada y sin contenido. Vistas disponibles:
`summary` (por defecto), `time`, `documents`, `empty` y `days`.

Privacidad: el log nunca sale del repositorio. Para borrarlo:
`rm -f .kb/events.jsonl`.

## Documentación

- Pública: `docs/public` → https://github.com/enerBydev/latex-Super-Skills-docs
- Interna (privada): `docs/internal` → `latex-Super-Skills-docs-internal`

La documentación híbrida se mantiene como submódulos para que el conocimiento
público sea compartible y la operación interna permanezca privada, sin
duplicar contenido.

## Licencia

Código: MIT. Contenido original de las skills y referencias: CC-BY-4.0.
Las fuentes citadas conservan su licencia (LPPL, GPL, CC, etc.); los libros se
referencian sin empaquetar su texto.
