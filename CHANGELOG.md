## [Unreleased]

### Corregido

- `audit`: un árbol distribuido (sin `.git`) con `docs/public` vacío avisa y
  omite el manifiesto en vez de fallar; en un repo real sigue siendo error.

# Changelog

Todas las cambios notables de este proyecto se documentan aquí.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/);
versionado [SemVer](https://semver.org/lang/es/).

## [0.3.1] - 2026-12-15

### Conocimiento

- `sync` de las fuentes P0/P1 remotas: 47 adquiridas (46 `fresh`), lockfile
  actualizado. Con el corpus real, el golden set pasa de 2/29 a 29/29 casos
  evaluables y la medición honesta es recall@5 = 0.3793 y MRR = 0.3161.

## [0.3.0] - 2026-12-15

### Añadido
- Adquisición: `fetch = "git"` clona en superficial y copia solo documentación
  indexable (`*.pdf`, `*.tex`, `*.md`, `*.txt`); respeta timeout/max_bytes,
  guarda `git_commit` en el lock y `--check` usa `git ls-remote` (F-05).
- Evaluación: el resumen de `eval` expone `coverage` y `quality_warning`, y
  `doctor` avisa cuando la cobertura del golden set es baja, en vez de dar un
  recall@k = 1.0 con dos casos por representativo (F-05).
- Referencias: caso verificado de KOMA-Script + babel español (`numbers=noenddot`
  reañadido por babel; arreglo `es-nosectiondot`) y lista cerrada de comandos de
  cita de biblatex con el contraejemplo `\textparencite` (F-07).

### Corregido
- Búsqueda: si el índice no devuelve nada, se consultan las referencias
  empaquetadas (CLI y MCP), sin alterar el ranking de los aciertos indexados;
  `index` poda documentos obsoletos solo cuando el conjunto de candidatos
  está completo (G-05).
- CLI/MCP encuentran la raíz del pack desde cualquier directorio (con aviso),
  `status` ya no marca `fresh` fuentes cuyo corpus no existe, `manual` no se
  descarga por HTTP (`api` se marca no soportado) y `--limit 0` significa “sin
  tope” también al indexar (G-04).
- MCP: `kb_search`/`kb_get`/`kb_cite` degradan a las referencias empaquetadas
  cuando no hay índice, igual que el CLI (G-02).
- `eval --strict` falla cuando la cobertura de casos evaluables es menor que
  `[eval].min_coverage` (G-02).
- `audit` funciona en el tarball de release: si `docs/public` no está, avisa y
  omite el manifiesto en vez de fallar (G-02).
- Instalación: todos los targets instalan el pack en una ruta estable y los
  adapters reciben la ruta real (`{{SKILL_ROOT}}` resuelto), de modo que las
  instrucciones ya no apuntan a un `SKILL.md` inexistente; Cursor y Copilot
  avisan si `--dest` es el home (G-01).
- Referencias y módulo de tablas: las recetas `tblr` con columna `S` cargan
  `siunitx` (`\UseTblrLibrary{siunitx}`) y llevan la cabecera entre llaves;
  un test de compilación las cubre (G-03).
- Versión: `VERSION` es la única fuente; `__version__` la deriva (falla en voz
  alta si falta), frontmatter de router y módulos alineado, README y Makefile
  sin duplicados ni versiones obsoletas (F-06).
- Referencias: entrada de Lamport corregida a `@book` (sin DOI ficticio) y
  `qpdf --check` ya no se presenta como verificación PDF/A: veraPDF valida la
  conformidad, qpdf solo la integridad y `pdffonts`/`pdfinfo` las fuentes y
  metadatos (F-03, F-04).
- CLI: `search`/`get`/`cite` degradan a las referencias empaquetadas cuando no
  hay índice (o está vacío), de modo que la recuperación determinista funciona
  en una instalación recién hecha; las consultas compuestas (`tikz-cd`) se
  tokenizan como el texto (F-02).
- Router y adapters: los módulos de dominio se leen como archivos
  (`skills/<nombre>/SKILL.md`); solo `latex-super-skills` se registra como
  skill. Se prohíbe invocar la herramienta de skills con los módulos y se fija
  el uso del CLI `tools/kb.py` antes de leer referencias (F-01, prueba de
  campo con agentes reales).
- Ruta rota en `adapters/CLAUDE.md` (`08-clases-plantillas.md`).

## [0.2.3] - 2026-12-14

### Cambiado

- CI: TeX Live y herramientas OCR (tesseract, poppler, fuentes) en la matriz de
  tests; los 8 tests de compilación y el test OCR real se ejecutan en todas las
  versiones de Python (371 passed, 0 skipped).
- El job de compilación ejecuta `pytest -m compile` en vez de compilar los
  snippets a mano, de modo que los mismos tests cuentan en ambos jobs.

## [0.2.2] - 2026-12-14

### Corregido

- Benchmark: nunca borra el directorio indicado con `--workdir` (solo su propio hijo; `--keep` lo reporta).
- Lock: no se envían validadores ETag/Last-Modified sin archivo local; un 304 sin archivo no se reporta como éxito.
- Embeddings: un fallo del modelo se traduce a `EmbeddingError` y search/index/benchmark degradan a FTS5 con aviso.
- Notas: se promueve exactamente el snapshot revisado y el destino se crea en exclusiva (sin symlinks fuera de `references/`).
- Triage: si falla el ledger, el reporte vuelve al inbox y el reintento completa.
- Tests de notas: fecha del fixture en UTC (pasan con TZ=UTC+14).

### Cambiado

- CI: el job de compilación ejecuta `pytest -m compile`, de modo que los 8 tests de compilación (6 snippets + 2 de notas) se ejecutan con TeX Live en vez de omitirse.

## [0.2.1] - 2026-12-14

### Añadido

- Empaquetado reproducible de release (`latexkb package`): tarball determinista,
  manifiesto embebido, SHA256 y verificación en consumidor limpio (IF-004).
- Reporte de cobertura regenerado desde la medición real.

### Corregido

- `eval`: recall y MRR se calculan solo sobre casos evaluables (una lista que
  terminaba en caso no evaluable anulaba la métrica).
- `audit`: el manifiesto se construye desde `git ls-files` y ya no incluye
  artefactos locales como `.coverage`.
- Contador de referencias del README (18) y cifras de cobertura documentadas.
- Lint y tipos de los módulos integrados (ruff/mypy limpios) y `lmodern` en el
  entorno TeX de CI.
- Tipos y estilo del módulo de empaquetado tras su integración.

## [0.2.0] - 2026-12-13

### Añadido

- GitFlow con main, develop y staging; políticas de rama y título como código.
- CI/CD: matriz Python 3.11/3.12, concurrencia, permisos mínimos, Actions pinneadas
  por SHA, CodeQL, Release con dry-run, back-merge automático, Dependabot y plantillas.
- Triage de inbox, métricas de uso por agente, MCP con recursos y prompts.
- OCR opcional, empaquetado reproducible, embeddings híbridos opcionales.
- Flujo de notas destiladas, glosario compartido, spokes latex-beamer,
  latex-thesis y latex-paper, y 3 referencias nuevas.
- Cobertura medida: 98 % (umbral 95 %); suite de 336 tests.
- 20 issues del backlog implementadas, verificadas de forma independiente e integradas.

### Corregido

- eval: recall y MRR se calculan solo sobre casos evaluables.
- audit: el manifiesto se genera desde archivos de git; .git de worktrees excluido.
- doctor ya no aborta con un índice ilegible.
- search --hybrid degrada a FTS5 con índices antiguos.

### Añadido

- Servidor MCP con recursos (`kb://status`, `kb://sources[/{id}]`,
  `kb://documents[/{doc_id}]`) y prompts (`kb_answer`, `kb_explain`,
  `kb_troubleshoot`, `kb_compare`, `kb_cite`) además de las herramientas,
  probados con JSON-RPC por stdio y con el SDK oficial de MCP.
- Métricas de uso por agente sobre las trazas (`LATEXKB_AGENT`): comando
  `usage` con vistas de resumen, tiempo, documentos recuperados y búsquedas sin
  resultados. Los eventos nuevos sanean los argumentos sensibles y los antiguos
  se agrupan como `unknown`/`unmeasured`.
- Glosario compartido `references/17-glosario.md` con IDs estables
  (`tex:pkg:`, `tex:concept:`, `tex:err:`) y test de validación.
- Empaquetado reproducible de release (`latexkb package`): tarball con
  manifiesto embebido, SHA256, verificación y doble build para detectar
  diferencias byte a byte.
- GitFlow operativo con ramas `main`, `develop` y `staging`.
- Política de PRs como código testeable (`kbstack.policy`): topología de ramas y
  títulos Conventional Commits.
- Workflows `PR Policy`, `Release`, `Sync Main to Develop` y `CodeQL`.
- CI por ramas con matriz Python 3.11/3.12, concurrencia, permisos mínimos,
  Actions pinneadas por SHA y jobs de instalador/workflow lint.
- Dependabot para GitHub Actions apuntando a `develop`.
- Plantilla de PR y formularios de issue (bug, CI/CD, feature).
- Documentación pública de branching, desarrollo y releases.
- Triage de inbox (`latexkb triage`): clasifica reportes, los enlaza con issues
  existentes y cierra solo lo procesado explícitamente, con ledger trazable.
- Flujo de notas destiladas `notes/` → revisión → `references/` con
  `latexkb notes list|review|promote`: valida frontmatter, fuentes, presupuesto,
  contenido y compila cada snippet LaTeX con un motor local antes de publicar.
- Embeddings híbridos opcionales junto a FTS5 (`kbstack.embeddings`):
  backends `fastembed`/`sentence-transformers` con carga perezosa, fusión RRF,
  `index --embeddings`, `search --hybrid`, comando `benchmark` y degradación
  con aviso claro cuando no hay backend.

### Cambiado

- `PLAN.md` y `BACKLOG.md` se movieron al repositorio interno
  `docs/internal`; el backlog vive ahora como 21 GitHub Issues enlazadas.
- Golden set de recuperación ampliado de 12 a 28 casos (`evals/golden.toml`):
  una entrada por referencia, 6 casos de error de compilación y alternativas
  locales/remotas reales. Nuevos tests en `tests/test_evals.py` verifican
  cobertura de referencias, IDs del registry y mínimos de casos.
- Medición del golden set. Solo documentación local de TinyTeX: 2 de 28 casos
  evaluables (KOMA-Script), recall@5 = 1.0. Con 20 fuentes remotas de muestra:
  recall@5 0.8182 → 0.7037 y MRR 0.5758 → 0.6574 al pasar de 12 a 28 casos
  (11 → 27 casos evaluables); el set ampliado es más difícil y cubre temas sin
  documentación indexada completa.

### Corregido

- `latexkb audit` ignora el archivo `.git` de los worktrees enlazados al
  comparar el manifiesto de archivos.

### Corregido

- `search --hybrid` y `benchmark` degradan a FTS5 con aviso en índices sin
  tabla `chunk_embeddings` (schema v1) en lugar de fallar.
- Las meta `embeddings:<modelo>:chunks` y `build_seconds` guardan el total
  almacenado y el coste acumulado, no solo la última corrida incremental.
- `FILE-MANIFEST.md` regenerado: sin la fila `.git` y con los archivos de
  embeddings.

## [0.1.0] - 2026-12-10

### Añadido

- Router `SKILL.md` y 6 skills de dominio: core, math, tables, bib, graphics, debug.
- 14 referencias destiladas con procedencia, licencia y fecha de verificación.
- `sources/registry.toml` con el catálogo curado de fuentes TeX/LaTeX.
- CLI `latexkb` (stdlib): validate, sync, index, search, get, cite, status,
  metrics, trace, doctor, audit, eval, report y pipeline.
- Servidor MCP stdio con herramientas `kb_search`, `kb_get`, `kb_status`, `kb_cite`.
- Pipeline de cinco pilares y workflows de CI y refresh.
- Adaptadores para Claude Code, OpenCode, Codex, Gemini CLI, Cursor y Copilot.
- Documentación híbrida en submódulos `docs/public` y `docs/internal`.
