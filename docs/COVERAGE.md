# Cobertura de tests

Cobertura medida con [coverage.py](https://coverage.readthedocs.io/) sobre el
paquete `tools/` (CLI `latexkb`, `kbstack` y servidor MCP). El umbral mínimo
es **95 %** (`fail_under` en `.coveragerc`); la última medición real es
**97 %** (3197 de 3306 sentencias).

Este archivo se regenera desde una medición real; no se edita a mano.

## Cómo reproducir

```bash
make coverage
# equivalente:
python3 -m coverage run -m pytest
python3 -m coverage report -m
python3 -m coverage xml -o reports/coverage/coverage.xml
```

## Configuración (`.coveragerc`)

- `source = tools`: solo código del proyecto.
- `patch = subprocess`: incluye los subprocesos que lanzan los tests de
  integración (CLI y MCP); sin esto la medición se hundiría.
- `fail_under = 95`: umbral acordado. Si baja, el job de tests falla.

## Resultado medido (3306 sentencias, 109 sin cubrir)

| Módulo | Sentencias | Cobertura |
|---|---:|---:|
| `tools/kb.py` | 6 | 100 % |
| `tools/kbstack/__init__.py` | 2 | 100 % |
| `tools/kbstack/__main__.py` | 2 | 100 % |
| `tools/kbstack/audit.py` | 190 | 100 % |
| `tools/kbstack/cli.py` | 578 | 96 % |
| `tools/kbstack/config.py` | 81 | 100 % |
| `tools/kbstack/doctor.py` | 75 | 100 % |
| `tools/kbstack/embeddings.py` | 212 | 100 % |
| `tools/kbstack/evals.py` | 70 | 100 % |
| `tools/kbstack/fetch.py` | 137 | 100 % |
| `tools/kbstack/frontmatter.py` | 81 | 100 % |
| `tools/kbstack/index.py` | 91 | 100 % |
| `tools/kbstack/metrics.py` | 24 | 100 % |
| `tools/kbstack/normalize.py` | 194 | 99 % |
| `tools/kbstack/notes.py` | 281 | 76 % |
| `tools/kbstack/policy.py` | 46 | 98 % |
| `tools/kbstack/registry.py` | 137 | 100 % |
| `tools/kbstack/release.py` | 192 | 91 % |
| `tools/kbstack/search.py` | 44 | 100 % |
| `tools/kbstack/store.py` | 66 | 100 % |
| `tools/kbstack/trace.py` | 107 | 100 % |
| `tools/kbstack/triage.py` | 308 | 100 % |
| `tools/kbstack/usage.py` | 151 | 100 % |
| `tools/mcp_server.py` | 231 | 100 % |
| **TOTAL** | **3306** | **97 %** |

## Líneas sin cubrir

Consulta `coverage report -m` para la lista exacta por archivo. Las pendientes
son defensivas o dependen de entorno (red, motor TeX, backend de embeddings).
Si una línea es inalcanzable de verdad, se justifica o se elimina: no se
excluye por conveniencia.
