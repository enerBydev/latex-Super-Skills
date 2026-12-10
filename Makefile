PY ?= python3

.PHONY: help test validate pipeline install audit metrics status clean compile

help:
	@echo "make test      - suite pytest"
	@echo "make validate  - valida registry, skills y manifiesto"
	@echo "make pipeline  - los cinco pilares de punta a punta"
	@echo "make install   - instala en los agentes detectados"
	@echo "make metrics   - snapshot de métricas"

test:
	$(PY) -m pytest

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

status:
	$(PY) tools/kb.py status

compile:
	$(PY) -m pytest -m compile

clean:
	rm -rf .pytest_cache reports .kb index corpus
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
