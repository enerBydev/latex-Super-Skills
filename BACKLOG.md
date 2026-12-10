# Backlog

Seguimiento del trabajo pendiente de `latex-Super-Skills`. El roadmap de alto
nivel vive en `PLAN.md` §9; este archivo lo convierte en items accionables con
criterio de aceptación.

Formato: `ID · prioridad · estado` y una línea de cierre verificable.
Estados: `pendiente`, `en curso`, `hecho`, `descartado`.
Prioridades: `P0` (bloquea v0.2), `P1` (v0.2), `P2` (después).

## Conocimiento (corpus, lockfile, evaluación)

| ID | P | Estado | Item y criterio de cierre |
|---|---|---|---|
| KB-001 | P0 | pendiente | **Poblar el corpus real.** En una máquina con TeX Live: `sync --local`, `index`, `search` devuelve resultados. Cerrado cuando `doctor` muestra documentos > 0. |
| KB-002 | P0 | pendiente | **Sincronizar fuentes P0 remotas** y commitear el lockfile. Cerrado cuando `status --strict` no marca `missing` en fuentes P0. |
| KB-003 | P0 | pendiente | **Primera medición real de recuperación:** `eval` con corpus, registrar `recall@k`/MRR y actualizar `docs/internal/metrics/BASELINE.md`. |
| KB-004 | P1 | pendiente | **Ampliar el golden set** de 12 a ≥ 25 casos, con un caso por referencia y al menos 5 de errores de compilación. |
| KB-005 | P1 | pendiente | **Triage del inbox**: convertir cada reporte en issue, fuente o referencia. Cerrado cuando `inbox` queda vacío y trazado. |
| KB-006 | P1 | pendiente | **Corpus en español**: indexar CervanTeX, Wikibooks español y traducción de lshort cuando la licencia lo permita. |
| KB-007 | P2 | pendiente | **Embeddings híbridos opcionales** junto a FTS5, con benchmark antes/después. |

## Skills y contenido

| ID | P | Estado | Item y criterio de cierre |
|---|---|---|---|
| SK-001 | P1 | pendiente | **Spokes nuevos**: `latex-beamer`, `latex-thesis`, `latex-paper` con referencias propias. |
| SK-002 | P1 | pendiente | **Profundizar referencias 02, 04 y 09** dentro del presupuesto de 6000 tokens. |
| SK-003 | P2 | pendiente | **Glosario compartido** con IDs estables (`tex:pkg:...`, `tex:concept:...`). |
| SK-004 | P2 | pendiente | **Notas destiladas**: flujo `notes/` → revisión → `references/` solo si compilan. |

## Interfaz y automatización

| ID | P | Estado | Item y criterio de cierre |
|---|---|---|---|
| IF-001 | P1 | pendiente | **MCP con recursos y prompts** además de tools; probado con un cliente real. |
| IF-002 | P1 | pendiente | **Materializar el backlog como GitHub Issues** con labels (`knowledge`, `skill`, `infra`). Cerrado cuando cada item tiene issue y este archivo enlaza. |
| IF-003 | P1 | pendiente | **Métricas de uso por agente** (qué referencia se cargó, qué búsqueda falló) respetando privacidad. |
| IF-004 | P2 | pendiente | **Empaquetado de release** (tarball reproducible + instrucciones de instalación). |
| IF-005 | P2 | pendiente | **OCR de PDFs escaneados** en la normalización. |

## Calidad e infraestructura

| ID | P | Estado | Item y criterio de cierre |
|---|---|---|---|
| QA-001 | P1 | pendiente | **Cobertura de tests** medida y publicada (`coverage.py`), con umbral mínimo acordado. |
| QA-002 | P2 | pendiente | **Lint estático** (`ruff`) y tipos (`mypy`) en CI, si no generan ruido. |
| QA-003 | P2 | pendiente | **Actualizar GitHub Actions** a versiones sin el aviso de deprecación de Node 20. |
| QA-004 | P2 | pendiente | **Benchmark de indexación completa de TeX Live** (tiempo/tamaño) y ajuste de `--limit`. |
| QA-005 | P2 | pendiente | **Prueba con un motor TeX local** (Tectonic o TeX Live) para no depender solo de CI en la compilación. |

## Seguimiento

- Deriva de fuentes: workflow `Refresh knowledge` (issue automático semanal).
- Huecos de agentes: `python3 tools/kb.py report "..." --kind gap`.
- Revisiones: `docs/internal/runbooks/020-knowledge-refresh.md`.
- Release: `docs/internal/runbooks/010-release.md`.

> `IF-002` es el puente: cuando el backlog viva en Issues, este archivo queda
> como índice y las Issues como fuente de verdad del estado.
