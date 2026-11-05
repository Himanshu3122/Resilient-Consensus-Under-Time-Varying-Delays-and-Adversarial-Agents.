# Convenience targets. Every target is a thin wrapper around a documented command.
PYTHON ?= python

.PHONY: install test test-fast lint format smoke reproduce clean

install:            ## editable install with dev tools
	$(PYTHON) -m pip install -e ".[dev]"

test:               ## full test suite, including slow exact-enumeration tests (~20-40 s)
	$(PYTHON) -m pytest

test-fast:          ## skip slow tests (~10 s)
	$(PYTHON) -m pytest -m "not slow"

lint:               ## static checks
	$(PYTHON) -m ruff check src tests
	$(PYTHON) -m ruff format --check src tests

format:
	$(PYTHON) -m ruff format src tests

smoke:              ## seconds-long pipeline check (not paper results)
	$(PYTHON) -m rdc run --config configs/smoke.toml --out results/smoke
	$(PYTHON) -m rdc analyze --results results/smoke

reproduce:          ## full paper protocol (~3-5 min on 14 threads) + comparison with reported values
	$(PYTHON) -m rdc run --config configs/paper.toml --out results/paper_full
	$(PYTHON) -m rdc analyze --results results/paper_full --reference reference/paper_reported.json

clean:
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__')]; [shutil.rmtree(p, ignore_errors=True) for p in ('.pytest_cache', '.ruff_cache', 'build', 'dist')]"
