# Smoke Test Report

Every entry below was executed while the repository was being built on 2026-11-05. Nothing listed as PASS was inferred without running it.

## Environment

| Item | Value |
|---|---|
| OS | Windows 11 Home (10.0.26200), Git Bash shell |
| CPU | Intel64 Family 6 Model 181 (14 logical processors) |
| Python | 3.15.1 (CPython, MSC v.1951, 64-bit) |
| Runtime dependencies | none (standard library only) |
| Dev tools | pytest 9.2.0, ruff 0.17.3 (installed into isolated virtual environments) |
| Docker | not installed on the machine |

## Results

| # | Test | Status | Command | Observed result | Notes |
|---|---|---|---|---|---|
| 1 | Clean install | PASS | `python -m venv venv_clean && pip install ".[dev]"` | exit 0; `resilient-delayed-consensus 1.0.0` installed | Fresh virtual environment |
| 2 | Entry point / import | PASS | `rdc --version`; `import rdc` | `rdc 1.0.0`; module imported from site-packages | |
| 3 | Lint | PASS | `ruff check src tests` | All checks passed | 7 findings fixed earlier (unused import, StrEnum, long lines, style) |
| 4 | Format | PASS | `ruff format --check src tests` | 24 files already formatted | |
| 5 | Config validation | PASS | `rdc validate-config --config configs/smoke.toml`; `configs/paper.toml` via tests | Valid; invalid configs rejected with exit 2 | 8 invalid-config cases in unit tests |
| 6 | Unit tests | PASS | `pytest tests/unit` | 60 passed in 0.12 s | |
| 7 | Integration tests | PASS | `pytest tests/integration` | 95 passed in 14.6 s | Includes 78 bit-for-bit regression runs against the original code and 2 slow enumeration tests |
| 8 | Smoke tests (CLI subprocesses) | PASS | `pytest tests/smoke` | 7 passed in 4.2 s | |
| 9 | Fast suite (CI default) | PASS | `pytest -m "not slow"` | 160 passed, 2 deselected in 11.5 s | |
| 10 | Smoke workflow (README) | PASS | `rdc run --config configs/smoke.toml --out results/smoke`; `rdc analyze --results results/smoke` | 37 runs; summary files written; exit 0 | Not paper results |
| 11 | Single simulation (README) | PASS | `rdc simulate --tau 5 --schedule adversarial --attack replay --seed 0` | `t_conv` 1544, `viol` 0, `rate` 0.99446 | |
| 12 | Counterexample (README) | PASS | `rdc simulate --graph counterexample --tau 1 --schedule adversarial --attack polarize --max-steps 500` | `t_conv` null, `D_final` 10.0, `viol` 0 | Proposition 1 behavior |
| 13 | Theorem 2 bound | PASS | `rdc bound` | log10(1−rho_th) from −22.2 (tau=0) to −459.1 (tau=20) | Matches Sec. VII-C |
| 14 | Exact certification | PASS | `rdc certify --n 20 --seed 0` | r5 true, r6 false, dmin 5, dmax 13, 91 edges; 4.6 s | |
| 15 | Counterexample certification | PASS | `rdc certify --counterexample --f 2` and `--f 1` | G_2: (3,3) true, 4-robust true, 5-robust false, not 3-robust after removing hubs; G_1 analogous | |
| 16 | Trace export | PASS | `rdc simulate ... --trace trace.csv` | CSV with header `k,D` | |
| 17 | Error handling | PASS | `rdc run --config configs/missing.toml` | `ERROR rdc: configuration file not found`; exit 2 | |
| 18 | Python API snippets (README, docs/simulation.md) | PASS | executed verbatim | `trim_update` → 5.0; seed-0 replay run 1544 steps; custom 5-node graph converged, 0 violations | |
| 19 | **Full paper protocol** | PASS | `rdc run --config configs/paper.toml` (14 workers) | 1,006 runs + 10 certificates. Run twice: 196.7 s (before lint refactors) and 373.4 s (final code, installed package, machine under other load) | The committed `results/paper/` is from the final-code run |
| 20 | **Comparison with reported values** | PASS | `rdc analyze --results ... --reference reference/paper_reported.json` | **118/118 reported values match** in both runs | `results/paper/comparison_with_paper.md` |
| 21 | Bit-for-bit vs. original `results.json` | PASS | Script comparing every record field | 960/960 instance runs identical in both runs; 36/36 counterexample runs and 10/10 certificates identical (first run) | |
| 22 | Multiprocessing determinism | PASS | `tests/integration/test_pipeline.py::test_multiprocessing_matches_serial` | 1 worker and 2 workers give identical records | |
| 23 | Docker build | BLOCKED | `docker build -t rdc .` | `docker: command not found` | Dockerfile written but not verified |
| 24 | API startup | NOT RUN | n/a | n/a | No API exists by design (see docs/architecture.md) |
| 25 | GitHub Actions CI | NOT RUN | n/a | n/a | Workflow written; requires pushing to GitHub. Python 3.11-3.13 and Linux therefore untested |

## Failures encountered and fixes

| Failure | Cause | Fix | Re-test |
|---|---|---|---|
| `test_growth_rgg_rejects_too_few_nodes` failed | Test bug: `n = 5` equals the seed-clique size `2r-1` and is valid | Use `n = 4` | PASS |
| `test_complete_graph_k_2r_minus_1_is_r_robust[1]` failed | Test bug: `K_1` is vacuously `r`-robust for every `r` | Parametrize `r ∈ {2,3,4}` | PASS |
| 8 ruff findings | Unused import, `str, Enum` → `StrEnum`, two long lines, style | Fixed | PASS |
| `python -m rdc` would re-run in worker processes (found on review) | Missing `__main__` guard; Windows spawns workers by importing the main module | Added guard before any multiprocessing run | Full run PASS |
| Validation shell: `rdc: command not found` | Test harness error: Windows path with a drive colon placed in `PATH` | Converted with `cygpath` | PASS |

## Remaining issues and observations

- The Docker image and CI were not executed (see rows 23 and 25).
- Wall-clock: 0.24-0.34 ms/step (N = 20) to 2.41-3.27 ms/step (N = 160) locally across the two full runs, versus 0.62-5.25 ms/step reported in the paper. Hardware and Python build dependent; not a reproduction failure.
- Exact certification of one N = 20 graph: 4.6 s alone, about 18 s per graph when ten run in parallel.
- `pip install .` creates `build/` and `src/*.egg-info` in the source tree; both were deleted after validation and are git-ignored.
