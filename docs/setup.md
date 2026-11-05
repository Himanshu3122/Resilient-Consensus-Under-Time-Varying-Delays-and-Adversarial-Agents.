# Setup

## Requirements

* Python **3.11 or newer** (the package uses `tomllib`, `enum.StrEnum`, and `datetime.UTC`).
* No runtime packages. `pytest` and `ruff` are needed only for development.
* Any OS. Validated locally on Windows 11 with Python 3.15.1. CI is configured for Ubuntu and Windows with Python 3.11-3.13.

## From a clean environment

```bash
git clone <repo-url> resilient-delayed-consensus
cd resilient-delayed-consensus
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
rdc --version
pytest -m "not slow"
```

## Without installation

The package is pure Python, so you can run it from the source tree:

```bash
PYTHONPATH=src python -m rdc --help          # Linux/macOS
$env:PYTHONPATH="src"; python -m rdc --help   # Windows PowerShell
```

`pytest` finds the package through `pythonpath = src` in `pytest.ini`.

## Docker

```bash
docker build -t rdc .
docker run --rm rdc simulate --tau 5
docker run --rm -v "$PWD/results:/app/results" rdc run --config configs/paper.toml --out results/paper_full
```

The image has no exposed ports; its entry point is the `rdc` CLI. (The Dockerfile was not built during repository creation because Docker was unavailable on that machine; see `SMOKE_TEST_REPORT.md`.)

## Make targets

`make install | test | test-fast | lint | format | smoke | reproduce | clean`. On Windows without `make`, run the commands shown in the `Makefile` directly.

## Worker processes

`rdc run` uses all CPUs by default. Override with `--workers N`, the `RDC_WORKERS` environment variable (see `.env.example`), or `[global].workers` in the config. Precedence: `--workers`, then `RDC_WORKERS`, then the config.
