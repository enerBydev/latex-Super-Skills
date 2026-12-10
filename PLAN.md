# PLAN DE INGENIERÍA — latex-Super-Skills

> Versión: 0.1.0 (MVP) · Fecha: 2026-12-10 · Autor: enerBydev + agente
> Este documento es el contrato del proyecto: toda fase, archivo y prueba
> existe porque aquí está justificado, y toda afirmación del plan se verifica
> con un comando reproducible.

## 1. Contexto y objetivo

Construir una **Super Skill de LaTeX** universal, viva y auto-actualizable para
agentes agénticos (CLI, Desktop y Cloud: OpenCode, Claude Code, Codex, Gemini
CLI, Cursor, Copilot…), con un pipeline de conocimiento activo y un pipeline de
verificación basado en cinco pilares: **Monitorear, Medir, Trazar, Observar y
Testear**.

El conocimiento se organiza en una base local-first (documentación de TeX Live
instalada, CTAN, LaTeX Project, motores, libros y comunidad), indexada y
consultable offline, con procedencia y licencia por fuente.

### 1.1 Restricciones verificadas del entorno

| Hecho verificado | Comando | Consecuencia de diseño |
|---|---|---|
| Usuario `enerby` (uid 1000); `/` no es escribible | `id`, `touch /...` | El proyecto vive en el espacio de usuario |
| `gh` autenticado como `enerBydev` con scope `repo` | `gh auth status` | Se pueden crear los repositorios del plan |
| SSH con GitHub funciona | `ssh -T git@github.com` | Submódulo interno por SSH |
| Python 3.12.3, SQLite 3.45.1 (FTS5), pytest 8.4.1 | `python3 --version` | CLI sin dependencias externas |
| `pdftotext`, `jq`, `curl`, `shellcheck` presentes | `command -v` | Normalización PDF y lint de shell reales |
| `pdflatex`, `lualatex`, `xelatex`, `latexmk`, `biber` ausentes | `command -v` | Pruebas de compilación *gated*; CI las ejecuta con TeX Live |
| Existen proyectos hermanos con convención docs public/internal | `ls ..` | Se adopta la misma familia de repos |

### 1.2 Decisiones de arquitectura

| ID | Decisión | Razón | Verificación |
|---|---|---|---|
| ADR-0001 | TOML para datos de máquina; YAML solo en frontmatter de skills | `tomllib` es stdlib; YAML exige dependencia | `python3 -c "import tomllib"` + tests |
| ADR-0002 | CLI Python stdlib + índice SQLite FTS5 | Cero instalación, portable a cualquier agente con shell | `pytest`, `latexkb doctor` |
| ADR-0003 | Hub-and-spoke: router + 6 skills de dominio, con presupuestos de contexto | *Progressive disclosure*: el agente carga solo lo necesario | `latexkb audit --budgets` |
| ADR-0004 | Docs híbridos como submódulos git (público HTTPS, interno SSH) | Separa conocimiento público de operación privada sin duplicar | `git submodule status` |
| ADR-0005 | Local-first: `texdoc`/`TEXMFDOCDIR` manda; red opcional y fijada por lockfile | La doc local coincide con el compilador instalado | `latexkb status` |
| ADR-0006 | Los cinco pilares son comandos de primera clase | La verificación es ejecutable, no retórica | `make pipeline` |
| ADR-0007 | Compilación de snippets *gated* por disponibilidad de motor | No se puede fingir un test que no corre; CI sí compila | `pytest -m compile` |

## 2. Arquitectura

### 2.1 Capas

```
┌──────────────────────────────────────────────────────────────┐
│  Agentes: SKILL.md router → skills/* → references/*           │  L3
├──────────────────────────────────────────────────────────────┤
│  Interfaces: latexkb CLI (shell) · mcp_server.py (MCP stdio)  │  L2
├──────────────────────────────────────────────────────────────┤
│  Recuperación: FTS5 search · get · cite · eval (recall@k)      │  L1
├──────────────────────────────────────────────────────────────┤
├  Conocimiento: registry.toml → sync → corpus/ → index/kb.sqlite│  L0
├──────────────────────────────────────────────────────────────┤
│  Fuentes: TeX Live local · CTAN · LaTeX Project · motores ·    │
│           libros · comunidad                                 │
└──────────────────────────────────────────────────────────────┘
```

### 2.2 Principios

1. **Una sola fuente de verdad**: el contenido vive una vez; las skills lo
   referencian por ID (`references/NN-*.md`).
2. **Degradación elegante**: nivel 0 lectura de archivos; nivel 1 shell (CLI);
   nivel 2 MCP. Ningún agente queda fuera.
3. **Nada sin procedencia**: cada referencia declara `sources:`, `license` y
   `last_verified`.
4. **Nada sin prueba**: cada pieza del pipeline tiene un test que la ejerce.
5. **El contexto es un presupuesto**: router ≤ 1500 tokens, referencia ≤ 6000,
   pack ≤ 40000 (estimados como caracteres/4).

## 3. Fases de desarrollo

Cada fase tiene entregables y **criterio de salida verificable**. No se avanza
con un criterio en rojo.

### F0 · Descubrimiento del entorno ✅
- Entregables: tabla 1.1 de este plan.
- Criterio de salida: hechos medidos, no supuestos.

### F1 · Plan y arquitectura
- Entregables: `PLAN.md`, ADRs en `docs/internal/decisions/`, manifiesto de
  archivos en `docs/public/FILE-MANIFEST.md`.
- Criterio: cada archivo del árbol aparece con función, razón y verificación.

### F2 · Repositorios y submódulos
- Entregables: repos `latex-Super-Skills` (público),
  `latex-Super-Skills-docs` (público) y `latex-Super-Skills-docs-internal`
  (privado); `docs/public` y `docs/internal` como submódulos fijados por commit.
- Criterio: `git submodule status` sin `-` ni `+`; `gh repo view` de los tres.

### F3 · Núcleo de conocimiento
- Entregables: `sources/registry.toml` (≥ 60 fuentes), `sources.lock.json`,
  módulos `registry`, `fetch`, `normalize`, `store`, `index`, `search`.
- Criterio: `latexkb validate`, `sync --local`, `index`, `search`, `get`,
  `cite` funcionan offline y tienen tests.

### F4 · Interfaz y observabilidad
- Entregables: `cli.py`, `trace.py`, `metrics.py`, `doctor.py`, `audit.py`,
  `evals.py`, `mcp_server.py`, `inbox/`.
- Criterio: `status`, `metrics`, `trace`, `doctor`, `report`, `eval` y las
  herramientas MCP responden JSON válido y quedan testeadas.

### F5 · Skills y contenido
- Entregables: `SKILL.md` router, 6 skills de dominio, 14 referencias, índice
  `references/INDEX.md`, adaptadores por agente.
- Criterio: `latexkb audit` sin errores; presupuestos en verde; toda
  referencia con procedencia y licencia.

### F6 · Pruebas y aseguramiento
- Entregables: suite `tests/` (unidad, integración CLI, MCP, shell, compilación
  gated), `evals/golden.toml`, snippets `.tex`.
- Criterio: `pytest` verde; `shellcheck` limpio; compilación ejecutada o
  *skip* explícito documentado.

### F7 · Automatización y ciclo vivo
- Entregables: `.github/workflows/ci.yml` y `refresh.yml`, `scripts/install.sh`,
  `scripts/pipeline.sh`, `Makefile`.
- Criterio: `make pipeline` reproduce localmente lo que CI ejecuta; el flujo
  semanal produce un informe de deriva y un PR.

### F8 · Cierre y release
- Entregables: `VERSION`, `CHANGELOG.md`, métricas base en
  `docs/internal/metrics/BASELINE.md`, push de los tres repos.
- Criterio: repos creados y sincronizados; `latexkb metrics` guardado;
  informe final con comandos y resultados.

## 4. Los cinco pilares (pipeline ejecutable)

| Pilar | Pregunta | Implementación | Artefacto |
|---|---|---|---|
| **Monitorear** | ¿Qué fuentes cambian o faltan? | `latexkb status` + `refresh.yml` (cron) | tabla/JSON de frescura y deriva |
| **Medir** | ¿Cuánto conocimiento y qué calidad? | `latexkb metrics`, `latexkb eval` | `reports/metrics.json`, recall@k, MRR |
| **Trazar** | ¿Qué hizo cada ejecución? | `latexkb trace`, run_id por comando, JSONL | `.kb/events.jsonl` |
| **Observar** | ¿Está sano el sistema? | `latexkb doctor`, `latexkb audit` | health score, hallazgos con severidad |
| **Testear** | ¿Funciona de verdad? | `pytest`, compilación de snippets, shellcheck | reporte de tests en CI |

`make pipeline` ejecuta en orden: `validate → index → eval → audit → doctor →
metrics → pytest → shellcheck`. Si un paso falla, el pipeline para.

## 5. Catálogo de archivos

Convención: **R** = razón de existencia, **V** = verificación. Los archivos de
los submódulos se catalogan en sus propios repositorios.

### 5.1 Raíz

| Archivo | Función | R | V |
|---|---|---|---|
| `PLAN.md` | Contrato del proyecto: fases, arquitectura, catálogo, riesgos | Única narrativa aprobada del desarrollo | revisión + coherencia con árbol real |
| `README.md` | Entrada humana: qué es, quickstart, instalación | Primera lectura del repo | enlaces locales válidos (`audit`) |
| `SKILL.md` | Router de la Super Skill | Punto de entrada de todo agente | `audit --budgets` |
| `MANIFEST.toml` | Grafo de skills y relaciones | Evita duplicación y enlaces rotos | `latexkb validate` |
| `AGENTS.md` | Instrucciones para agentes que trabajan EN el repo | Separar “usar la skill” de “desarrollarla” | revisión |
| `kb.toml` | Configuración: rutas, presupuestos, eval k | Parámetros sin hardcode | `test_config_registry.py` |
| `VERSION` | Versión única | Release y cache-busting | `latexkb --version` |
| `CHANGELOG.md` | Historial de conocimiento y código | Auditar el “conocimiento vivo” | revisión por release |
| `CONTRIBUTING.md` | Cómo añadir fuentes/skills sin romper el contrato | Escalabilidad del proyecto | enlaza `make pipeline` |
| `SECURITY.md` | Modelo de amenaza resumido y reporte | El corpus externo es dato no confiable | revisión |
| `LICENSE` | MIT para código; CC-BY-4.0 para contenido | Claridad legal | `audit --licenses` |
| `Makefile` | Interfaz estable (`make test`, `make pipeline`, `make install`) | Un solo comando por intención | ejecución en CI |
| `pytest.ini` | Configuración de markers (`compile`) y rutas | Tests determinísticos | `pytest --collect-only` |
| `.gitignore` | Excluye corpus, índice y reportes generados | Solo se versiona lo reproducible | `git status` limpio |
| `.gitattributes` | Normaliza LF y binarios | Hashing estable entre sistemas | `git check-attr` |
| `.editorconfig` | Estilo uniforme | Consistencia de contribuciones | revisión |

### 5.2 `tools/`

| Archivo | Función | R | V |
|---|---|---|---|
| `tools/kb.py` | Entrypoint: `python3 tools/kb.py …` | Invocable sin instalar | `test_cli.py` |
| `tools/mcp_server.py` | Servidor MCP stdio (JSON-RPC) | Agentes Desktop/Cloud sin shell | `test_mcp.py` |
| `kbstack/config.py` | Rutas, carga de `kb.toml`, utilidades | Estado compartido explícito | `test_config_registry.py` |
| `kbstack/registry.py` | Carga/valida `registry.toml` y lockfile | Contrato de fuentes | `test_config_registry.py` |
| `kbstack/frontmatter.py` | Parser del subconjunto YAML usado en skills | Validar sin dependencias | `test_frontmatter.py` |
| `kbstack/trace.py` | run_id, spans, eventos JSONL | Pilar Trazar | `test_trace_metrics.py` |
| `kbstack/fetch.py` | Descarga HTTP condicional + descubrimiento local | Local-first y red opcional | `test_fetch.py` |
| `kbstack/normalize.py` | PDF/HTML/TEX→texto, chunking con secciones y páginas | Calidad de recuperación | `test_normalize.py` |
| `kbstack/store.py` | Esquema SQLite/FTS5 y consultas | Persistencia reconstruible | `test_store.py` |
| `kbstack/index.py` | Recorre corpus y construye el índice | Separación cómputo/almacén | `test_index_search.py` |
| `kbstack/search.py` | Saneamiento de consultas, bm25, snippets | Precisión y seguridad | `test_index_search.py` |
| `kbstack/metrics.py` | Snapshot de métricas | Pilar Medir | `test_trace_metrics.py` |
| `kbstack/evals.py` | Golden set, recall@k, MRR | Calidad medible, no intuitiva | `test_evals.py` |
| `kbstack/audit.py` | Manifiesto, presupuestos, procedencia, licencias, enlaces | Pilar Observar | `test_audit.py` |
| `kbstack/doctor.py` | Diagnóstico de entorno y salud | Observabilidad local | `test_cli.py` |
| `kbstack/cli.py` | argparse, salida JSON, códigos de salida | Interfaz única | `test_cli.py` |

### 5.3 `sources/`, `references/`, `skills/`

| Archivo | Función | R | V |
|---|---|---|---|
| `sources/registry.toml` | Catálogo curado de fuentes con tipo, URL, licencia, prioridad | Una entrada por fuente de conocimiento | `validate` + `audit --provenance` |
| `sources/sources.lock.json` | Versiones/hashes/fechas fijadas | Reproducibilidad y frescura | `status --strict` |
| `references/INDEX.md` | Mapa de referencias con fecha de verificación | Progressive disclosure | `audit --links` |
| `references/00-mapa.md` … `13-comunidad.md` | Conocimiento destilado por dominio, con procedencia | El contenido real de la skill | presupuestos + enlaces |
| `skills/latex-core/SKILL.md` | Fundamentos, clases, paquetes, errores comunes | Trabajo diario | `audit --budgets` |
| `skills/latex-math/SKILL.md` | Matemáticas, entornos, alineación, unicode-math | Caso dominante en ciencia | idem |
| `skills/latex-tables/SKILL.md` | booktabs/tabularray/longtable/multirow/siunitx | Segundo caso dominante | idem |
| `skills/latex-bib/SKILL.md` | biblatex/biber, estilos, exportadores | Producción académica | idem |
| `skills/latex-graphics/SKILL.md` | TikZ/pgfplots/PSTricks/Asymptote/figuras | Figuras reproducibles | idem |
| `skills/latex-debug/SKILL.md` | Logs, errores, overfull/underfull, biber, fuentes | Ahorra horas de fricción | idem |
| `adapters/*` | Puntos de entrada por agente (AGENTS/CLAUDE/GEMINI/cursor/copilot/opencode) | Universalidad real | `install.sh` + revisión |

### 5.4 `evals/`, `tests/`, `scripts/`, `.github/`

| Archivo | Función | R | V |
|---|---|---|---|
| `evals/golden.toml` | Preguntas → documentos esperados | Medir recuperación, no opinión | `latexkb eval` |
| `evals/snippets/*.tex` | Ejemplos compilables por referencia | “Compila o no existe” | `pytest -m compile` / CI |
| `tests/conftest.py` | Fixtures: corpus sintético, entorno aislado | Tests sin red ni TeX | `pytest` |
| `tests/test_*.py` | 12 módulos de prueba (unidad, integración, MCP, shell, compilación) | Cada módulo del pipeline probado | `pytest` |
| `scripts/pipeline.sh` | Orquestador local de los cinco pilares | Reproducir CI | `make pipeline` |
| `scripts/install.sh` | Instala en agentes por target, idempotente y con backup | Adopción real | `test_install_sh.py` + shellcheck |
| `.github/workflows/ci.yml` | Push/PR: pytest, shellcheck, audit, compile con TeX Live | Puerta de calidad | ejecución en GitHub |
| `.github/workflows/refresh.yml` | Cron: detecta deriva, reconstruye índice, abre PR | Conocimiento vivo | `workflow_dispatch` |
| `inbox/.gitkeep` | Buzón de feedback de agentes | Ciclo de mejora | `latexkb report` |
| `docs/README.md` | Explica la política de documentación híbrida | Evita dudas al contribuir | revisión |
| `docs/public` | Submódulo público (arquitectura/guías/referencia) | Conocimiento compartible | `git submodule status` |
| `docs/internal` | Submódulo privado (ADRs/runbooks/métricas/seguridad) | Operación y decisiones | `git submodule status` |

## 6. Estrategia de pruebas

| Nivel | Qué prueba | Cómo |
|---|---|---|
| Unidad | registry, frontmatter, normalize, store, search, trace, metrics, evals | pytest con fixtures temporales |
| Integración | CLI completa sobre un corpus sintético | `subprocess` sobre `tools/kb.py` |
| Protocolo | MCP initialize / tools/list / tools/call | pipes JSON-RPC en `test_mcp.py` |
| Shell | `install.sh` idempotente y con backup | pytest + `shellcheck` |
| Datos | Cada `sources:` de una referencia existe en el registry | `latexkb audit --provenance` |
| Contexto | Presupuestos de tokens | `latexkb audit --budgets` |
| Compilación | Snippets `.tex` | `pytest -m compile` si hay motor; TeX Live en CI |
| Recuperación | recall@k y MRR del golden set | `latexkb eval --json` |

Criterio de “totalmente probado”: suite verde, salvo *skips* de compilación
cuando no hay motor (documentado y ejecutado en CI); sin fallos silenciosos.

## 7. Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Sin TeX local no se compilan snippets | Alto | Tests gated + CI con TeX Live + intento de motor en espacio de usuario |
| Fuentes cambian o desaparecen | Alto | lockfile, `status`, refresh semanal, mirrors de CTAN |
| Licencias de libros/documentos | Medio | `packaging = pointer-only` para libros, auditoría de licencias |
| Explosión de contexto | Medio | presupuestos duros en `audit` |
| YAML frágil sin dependencias | Bajo | TOML en máquina; parser mínimo solo para frontmatter |
| Autenticación del submódulo privado | Bajo | SSH documentado + alternativa HTTPS con token |
| Contenido externo malicioso | Medio | el corpus es dato no confiable; nunca se ejecuta; PR revisado |
| Deriva de versiones de agentes | Medio | adaptadores aislados; formato común SKILL.md |

## 8. Definition of Done (MVP 0.1.0)

1. `pytest` verde (o skips de compilación justificados y visibles).
2. `make pipeline` verde de punta a punta.
3. `latexkb audit` con 0 errores y presupuestos en verde.
4. `latexkb doctor` con health ≥ 90.
5. Los tres repositorios existen y los submódulos están fijados por commit.
6. `docs/public/FILE-MANIFEST.md` coincide con el árbol real.
7. Métricas base registradas en `docs/internal/metrics/BASELINE.md`.
8. Informe final con comandos ejecutados y resultados.

## 9. Roadmap posterior al MVP

- v0.2: más spokes (beamer, tesis, editorial, pstricks) y referencias de mayor profundidad.
- v0.3: embeddings opcionales junto a FTS5; evaluación híbrida.
- v0.4: servidor MCP con recursos y prompts, no solo tools.
- v0.5: corpus multilingüe (español) destilado y golden set ampliado.
- Continuo: refresh semanal, triage de `inbox/`, revisión de deriva.
