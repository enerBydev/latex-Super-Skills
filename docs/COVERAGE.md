# Cobertura de tests

Cobertura medida con [coverage.py](https://coverage.readthedocs.io/) sobre el
paquete `tools/` (CLI `latexkb`, `kbstack` y servidor MCP). El umbral mínimo
es **95 %** (`fail_under` en `.coveragerc`); la última medición real es
**99 %** (1594 de 1601 sentencias).

## Cómo reproducir

Con `coverage` instalado (`python3 -m pip install coverage`):

```bash
make coverage
# o, equivalente:
python3 -m coverage run -m pytest
python3 -m coverage report
python3 -m coverage xml -o reports/coverage/coverage.xml
python3 -m coverage html -d reports/coverage/html
```

El pipeline completo lo ejecuta de forma opcional: `scripts/pipeline.sh` mide
la cobertura si `coverage` está disponible y, si no, corre solo `pytest`.
En CI (job *Tests*) se instala con `pip install --upgrade pip pytest coverage`,
se publica `coverage.xml` como artefacto y el umbral hace fallar el job.

## Configuración

`.coveragerc`:

- `source = tools`: solo se mide código del proyecto, no los tests.
- `patch = subprocess`: los tests de integración lanzan el CLI y el servidor
  MCP como subprocesos; sin esta opción su cobertura se perdería (la medición
  bajaría de 99 % a 62 %).
- `fail_under = 95`: umbral acordado. La medición real es 99 %, así que queda
  margen para diferencias de entorno (Python 3.11/3.12, herramientas opcionales
  como `pdftotext`) sin volver el umbral ficticio.

## Resultado medido

Medición del 2026-12-13 con Python 3.12: `185 passed, 3 skipped` (los tests de
compilación LaTeX se omiten si no hay motor TeX).

| Módulo | Sentencias | Cubiertas |
|---|---:|---:|
| `tools/kb.py` | 6 | 100 % |
| `tools/kbstack/__init__.py` | 2 | 100 % |
| `tools/kbstack/__main__.py` | 2 | 100 % |
| `tools/kbstack/audit.py` | 179 | 100 % |
| `tools/kbstack/cli.py` | 312 | 98 % |
| `tools/kbstack/config.py` | 75 | 100 % |
| `tools/kbstack/doctor.py` | 68 | 100 % |
| `tools/kbstack/evals.py` | 63 | 100 % |
| `tools/kbstack/fetch.py` | 123 | 100 % |
| `tools/kbstack/frontmatter.py` | 81 | 100 % |
| `tools/kbstack/index.py` | 86 | 100 % |
| `tools/kbstack/metrics.py` | 24 | 100 % |
| `tools/kbstack/normalize.py` | 132 | 99 % |
| `tools/kbstack/policy.py` | 46 | 98 % |
| `tools/kbstack/registry.py` | 134 | 100 % |
| `tools/kbstack/search.py` | 43 | 100 % |
| `tools/kbstack/store.py` | 67 | 100 % |
| `tools/kbstack/trace.py` | 60 | 100 % |
| `tools/mcp_server.py` | 98 | 100 % |
| **Total** | **1601** | **99 %** |

## Líneas sin cubrir

Siete sentencias defensivas o inalcanzables en tests de caja negra:

- `cli.py`: rama sin `--local`/`--source` del `sync` (requiere red real),
  `not-modified` en `sync` sin `--check` (requiere HTTP 304), y el manejo de
  `KeyboardInterrupt` / `LATEXKB_DEBUG`.
- `normalize.py`: decodificación UTF-8 con `errors="replace"`, inalcanzable
  porque Latin-1 nunca falla.
- `policy.py`: título convencional con descripción vacía, inalcanzable porque
  el formato ya se rechaza antes.

Los huecos restantes no justifican tests artificiales; el umbral de 95 % los
absorbe.
