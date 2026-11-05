# Implementation Status

Status as of v1.0.0 (2026-11-05). See `docs/paper_implementation_mapping.md` for the item-by-item mapping and `docs/assumptions.md` for every assumption.

## Fully implemented

Directly specified by the paper, and verified against the original research code and the reported numbers:

- **Algorithm 1**: timestamp-free delayed W-MSR trimming and uniform-weight convex update (`dynamics.py`).
- **Eq. (1)**: bounded-delay channel with pre-history `x(s) = x(0)` (`channel.py`).
- **Delay schedules**: random, fixed maximal, and the polarizing scheduler of **Algorithm 2** (`channel.py`).
- **Attacks**: constant, oscillating, polarize (malicious, through the channel), and stale replay (Byzantine) (`attacks.py`).
- **Metrics**: window hull and diameter (Eq. (3)-(4)), hull violations, excursion, `T_eps`, fitted rate, time constant (Eq. (7)) (`metrics.py`, `simulate.py`).
- **Graphs**: `r`-robust growth construction (Sec. VI-A) and the counterexample family `G_F` (Sec. V-E) (`graphs.py`).
- **Exact certification**: `r`-robustness and `(r,s)`-robustness by enumeration (`robustness.py`).
- **Theorem 2**: horizon and rate bound (`theory.py`).
- **Full experimental protocol**: grid, ablation, scalability, counterexample, trajectories, certification (`configs/paper.toml`, `experiments.py`).
- **All results tables**: Tables III–VII, Sec. VII-A/B/C statistics, and comparison with the reported values (`analysis.py`).
- **CLI**, TOML configuration with validation, run metadata, parallel execution.

## Partially implemented

| Component | What is missing | Why |
|---|---|---|
| Strict robustness (manuscript Sec. V-E, citing Yuan and Ishii 2025) | Only robustness after removing a *given* set; no enumeration over all `F`-local sets | Enough to verify the manuscript's statement about `G_F`. A full certifier is expensive and the paper does not use one |
| Scheduled-delay threat model (Sec. IV-B) | Only the polarizing heuristic; no worst-case scheduler | The paper evaluates only the heuristic |
| Directed graphs | The API accepts in-neighbor lists, but generators and tests are undirected | The paper's experiments are undirected |
| `(F+1,F+1)` check of `G_3` | Supported but impractically slow (`3^17` pairs) | The paper also stops at `F ≤ 2` |

## Not implemented

| Component | Reason |
|---|---|
| Figure rendering | Avoids a plotting dependency. All figure data are produced (`trajectories.jsonl`, `summary.json`, `--trace` CSV), and the manuscript's figures are pgfplots code |
| REST API, UI, database, message queue, Kubernetes | The paper defines no service; they would add dependencies without serving reproduction |
| Asynchronous updates, packet loss, vector states, time-varying graphs | Outside the paper's model |
| Pretrained models / datasets | Not applicable: no learning component, all inputs generated from seeds |
| Docker image build verification | Docker was unavailable on the build machine (Dockerfile written, not built) |

## Technical debt

- **Pure Python**: about 0.24-0.34 ms/step at N = 20 and 2.4-3.3 ms/step at N = 160 on the validation machine. Sweeps at N ≥ 1,000 would need a NumPy or compiled backend.
- **Exponential certification**: hard limit of 24 nodes.
- **Python-version sensitivity**: bit-identical reproduction relies on `random.Random` streams. Validated locally on Python 3.15.1 only; CI covers 3.11-3.13 but has not run yet.
- **Statistics inherited from the paper**: OLS standard errors ignore clustering by graph; no confidence intervals. Kept as-is for fidelity.
- **`reference/paper_reported.json` is a hand transcription** of the manuscript tables. It must be updated if the manuscript changes.

## Recommended next steps

1. Run CI on GitHub to confirm reproduction on Python 3.11-3.13 and Linux.
2. Build and smoke-test the Docker image.
3. Add a worst-case delay-schedule search (e.g., greedy or MILP) as a new schedule, keeping the paper's heuristic as default.
4. Add clustered-bootstrap confidence intervals as an *additional* analysis output.
5. Add a MILP robustness backend for N > 24 and a full strict-robustness certifier.
6. Optional NumPy backend behind the same `simulate` interface, with regression tests against the pure-Python path.
7. Optional plotting module (`matplotlib` extra) for Figs. 5-7.

## Research reproducibility

| What | Can it be reproduced? |
|---|---|
| Every value in the paper's results tables | **Yes, reproduced locally**: 118/118 match (`results/paper/comparison_with_paper.md`) |
| Raw per-run records of the original research code | **Yes**: 960/960 instance runs, 36/36 counterexample runs, 10/10 certificates bit-identical |
| Theorem 2 bound values in Sec. VII-C | Yes (−22.2 to −459.1 in log10) |
| Robustness claims for `G_F` (`F ≤ 2`) and `G_F` not strictly robust | Yes (`rdc certify --counterexample`) |
| `2F`-robustness of `G_3` | Supported; not re-run during validation |
| Timings (ms/step, runtime) | Hardware dependent; not reproducible by design |
| Figures as images | Data reproduced; rendering not included |

## Production readiness assessment

This is a research reference implementation, not a production system. Scores are out of 10.

| Dimension | Score | Justification |
|---|---|---|
| Architecture | 8 | Clear layering (dynamics → simulation → experiments → analysis), zero dependencies, nothing superfluous |
| Code quality | 8 | Type hints, docstrings, validated configs, ruff-clean, small functions; the simulation loop is intentionally kept close to the original for fidelity |
| Maintainability | 8 | 162 tests including bit-for-bit regression; paper-to-code mapping; documented assumptions |
| Scalability | 4 | Pure Python, single machine, exponential certification; adequate for the paper's sizes only |
| Reliability | 7 | Deterministic, input validation, explicit errors; CI not yet run remotely; Docker unverified |
| Security | 6 | No network surface, no secrets, safe config parsing (`tomllib`), validated names and paths; not audited |
| Reproducibility | 9 | Full paper reproduced locally with exact matches; only cross-version and cross-platform runs remain unverified |
| Documentation | 8 | README, nine docs pages (including the mapping and assumptions), and both status reports |
