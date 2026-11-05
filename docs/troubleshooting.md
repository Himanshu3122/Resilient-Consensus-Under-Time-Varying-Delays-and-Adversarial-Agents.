# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'rdc'` | Package not installed | `pip install -e .`, or set `PYTHONPATH=src` |
| `ModuleNotFoundError: No module named 'tomllib'` | Python older than 3.11 | Use Python 3.11+ |
| `configuration file not found` | Relative path from the wrong directory | Run from the repository root or pass an absolute path |
| `unknown values [...]; allowed [...]` | Typo in an attack or schedule name | Use `constant`, `oscillating`, `polarize`, `replay` / `random`, `fixed`, `adversarial` |
| `has unknown keys` | Misspelled key in a TOML section | Compare with `configs/paper.toml` |
| `exact enumeration over 2^n subsets is infeasible` | `rdc certify` or a robustness check with more than 24 nodes | Exact certification is exponential. Use the construction certificate, as the paper does for N > 20 |
| `rdc certify --counterexample --f 3` seems to hang | `(4,4)`-robustness enumerates `3^17` ≈ 1.3e8 pairs in pure Python | Expected; the paper checks `(F+1,F+1)` only for `F ≤ 2` |
| Full run is slow | Default workers = CPU count; pure Python | Check `--workers`/`RDC_WORKERS`; expect about 3-5 min on 14 threads, proportionally longer on fewer |
| Worker processes start the CLI again (Windows/macOS) | Custom script without a `__main__` guard calling `run_experiments` | Wrap the call in `if __name__ == "__main__":` |
| Some runs show `t_conv: null` | Not converged within `max_steps` | Expected for F-hat ≠ F in the ablation and for the counterexample; otherwise raise `max_steps` |
| `comparison_with_paper.md` shows `NO` rows | Changed configuration, modified code, or a different Python `random` implementation | Use `configs/paper.toml` unchanged and run `pytest tests/integration/test_regression_original.py` |
| `ms/step` differs from the paper | Hardware dependent | Not a reproducibility failure |
