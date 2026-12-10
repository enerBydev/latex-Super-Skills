# AGENTS.md — instrucciones para agentes que trabajan EN este repositorio

Este archivo no es la skill: es la guía de desarrollo del proyecto. La skill
que consumen los agentes finales es `SKILL.md`.

## Qué es este repo

Super Skill de LaTeX + la base de conocimiento y el pipeline que la verifican.
Contenido canónico: `SKILL.md`, `skills/`, `references/`, `sources/`, `tools/`.
Generado y nunca versionado: `corpus/`, `index/`, `reports/`, `.kb/`, `dist/`.

## Comandos

- `make test` — suite completa (debe quedar verde).
- `python3 tools/kb.py validate` — esquema del registry, frontmatter y presupuestos.
- `python3 tools/kb.py audit` — manifiesto de archivos, procedencia, licencias y enlaces.
- `python3 tools/kb.py eval` — recall@k y MRR del golden set.
- `python3 tools/kb.py doctor` — salud del entorno.
- `make pipeline` — todos los pilares en orden.

## Ramas y PRs

- `develop` es la rama de integración: el trabajo rutinario se abre contra ella.
- `staging` es QA temporal; `main` es producción.
- Ramas de trabajo: `feature/*`, `fix/*`, `docs/*`, `ci/*`, `test/*`…
- Título del PR: Conventional Commits (`feat:`, `fix(scope):`, `ci:`…).
- PR Policy valida topología y título con `tools/kbstack/policy.py`.

## Convenciones

- El cuerpo de skills y referencias es en español; los `description` de las
  skills incluyen disparadores en español e inglés.
- Un tema tiene un solo dueño: consulta la tabla del router `SKILL.md`.
- Presupuestos (caracteres/4): SKILL.md ≤ 1500 tokens, referencia ≤ 6000,
  pack ≤ 40000. `audit` falla si se exceden.
- Toda referencia declara `sources:` (IDs que existen en `sources/registry.toml`),
  `license` y `last_verified`.
- Nada de stubs: no se crea una skill o referencia sin contenido real.
- TOML para datos de máquina; YAML solo en frontmatter de skills.
- Al añadir o quitar archivos, actualiza `docs/public/FILE-MANIFEST.md` o
  `audit --manifest` fallará.

## Definition of done para cualquier cambio

`make pipeline` verde, presupuestos en verde y artefactos generados fuera del
commit.
