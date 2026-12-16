PY ?= python3

.PHONY: help test coverage lint validate pipeline install audit metrics package status compile clean

help:
	@echo "make test      - suite pytest"
	@echo "make coverage  - suite con cobertura (umbral 95%)"
	@echo "make lint      - análisis estático (ruff + mypy)"
	@echo "make validate  - valida registry, skills y manifiesto"
	@echo "make pipeline  - los cinco pilares de punta a punta"
	@echo "make install   - instala en los agentes detectados"
	@echo "make audit     - audita procedencia, licencias y enlaces"
	@echo "make metrics   - snapshot de métricas"
	@echo "make package   - tarball reproducible en dist/ (doble build)"
	@echo "make status    - estado del conocimiento y del entorno"
	@echo "make compile   - snippets compilables (requiere TeX)"
	@echo "make clean     - limpia artefactos generados"

test:
	$(PY) -m pytest

coverage:
	$(PY) -m coverage run -m pytest
	$(PY) -m coverage report
	mkdir -p reports/coverage
	$(PY) -m coverage xml -o reports/coverage/coverage.xml

lint:
	$(PY) -m ruff check tools tests scripts
	$(PY) -m mypy

validate:
	$(PY) tools/kb.py validate

pipeline:
	bash scripts/pipeline.sh

install:
	bash scripts/install.sh --target all --dest "$$HOME"

audit:
	$(PY) tools/kb.py audit

metrics:
	$(PY) tools/kb.py metrics

package:
	$(PY) tools/kb.py package --check

status:
	$(PY) tools/kb.py status

compile:
	$(PY) -m pytest -m compile

clean:
	rm -rf .pytest_cache reports .kb index corpus
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
