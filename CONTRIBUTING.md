# Contributing

Thank you for helping improve `rdc`. This is a research codebase: correctness and reproducibility come before features.

## Ground rules

1. **Do not change the scientific setup silently.** `tests/integration/test_regression_original.py` checks that seeded runs reproduce the original research code bit for bit. If a change alters results on purpose (e.g., a new delay model), add it as a new option with a new name and leave the default behavior unchanged.
2. **Every number in a paper table must come from code.** Do not edit `reference/paper_reported.json` except to fix a transcription error, and say so in the pull request.
3. **No runtime dependencies** without discussion. The package is standard-library only on purpose.

## Workflow

```bash
pip install -e ".[dev]"
make lint        # ruff check + format check
make test-fast   # under ~10 s
make test        # includes exact enumeration tests
```

* Add tests for new behavior: unit tests in `tests/unit`, cross-module behavior in `tests/integration`.
* Use type hints and docstrings. Name things after the paper's notation where practical (`tau`, `f_hat`, `D(k)`).
* Update `docs/paper_implementation_mapping.md` when you implement something from the paper, and `docs/assumptions.md` when you introduce an assumption.
* Add an entry to `CHANGELOG.md`.

## Good first contributions

See "Recommended Next Steps" in `IMPLEMENTATION_STATUS.md`: worst-case delay-schedule search, directed-graph experiments, a MILP robustness backend, NumPy acceleration.
