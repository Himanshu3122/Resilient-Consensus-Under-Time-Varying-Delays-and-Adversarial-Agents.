# Resilient Delayed Consensus (`rdc`)

Reference implementation of **timestamp-free W-MSR consensus under bounded time-varying delays and adversarial agents**, together with exact graph-robustness certification and the complete experiment pipeline of the paper:

> *Resilient Consensus Under Time-Varying Delays and Adversarial Agents: Safety, Rates, and Delay-Induced Equivocation.* Anonymous Author(s), under review.

[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-blue)](.github/workflows/ci.yml) ![Python](https://img.shields.io/badge/python-3.11%2B-blue) ![Dependencies](https://img.shields.io/badge/runtime%20deps-none-brightgreen) ![License](https://img.shields.io/badge/license-MIT-green)

---

## Why this exists

Multi-agent systems (drone swarms, sensor networks, microgrids, clock synchronization) agree on a value by repeatedly averaging what their neighbors send. A few malicious agents can drag that average anywhere. **W-MSR** defends against this by having every agent discard the `F` most extreme values above and below its own state before averaging. Its guarantees, however, were mostly proven for synchronous, delay-free communication.

Real networks delay, reorder, and replay messages, and timestamps cannot be trusted when an adversary controls its own clock. This repository implements and tests the delayed, timestamp-free rule studied in the paper:

| Result in the paper | What it says | Where it is exercised here |
|---|---|---|
| **Theorem 1** (window-hull safety) | Normal states never leave the hull of the last `tau+1` steps, for any adversary and any delay `<= tau` | `tests/integration/test_theorems.py`, `viol` metric |
| **Theorem 2** (delay-taxed consensus) | `(F+1)`-strictly robust graphs (in particular `(2F+1)`-robust ones) reach consensus; horizon `H = |N|(tau+1)+tau` | `rdc bound`, `src/rdc/theory.py`, `scripts/revision/strict_robustness_check.py` |
| **Proposition 1** (delay-induced equivocation) | With `tau >= 1`, broadcasting adversaries that schedule only their own messages block consensus on the graph `G_F`, which is `(F+1,F+1)`- and `2F`-robust for every `F` | `rdc simulate --graph counterexample`, counterexample runs, `scripts/revision/own_timing_counterexample.py` |
| **Benchmark** | 1,006 runs on exactly certified graphs | `configs/paper.toml` |

**No machine learning is involved.** There is no dataset, training, or model checkpoint: the "data" are seeded synthetic graphs and the "experiments" are deterministic simulations.

## Reproduction status

| Claim | Status |
|---|---|
| Every number in the paper's results tables (Tables III–VII, medians, safety counts) | **Reproduced locally:** 118/118 values match after the paper's rounding ([`results/paper/comparison_with_paper.md`](results/paper/comparison_with_paper.md)) |
| Raw run records of the original research code | **Bit-identical:** 960/960 instance runs, 36/36 counterexample runs, 10/10 certificates |
| Wall-clock timings (ms/step, total runtime) | Hardware dependent; not compared |

See [`SMOKE_TEST_REPORT.md`](SMOKE_TEST_REPORT.md) for exactly what was executed.

## Architecture

```mermaid
flowchart LR
    CFG["configs/*.toml"] --> EXP["experiments.py<br/>job builder + process pool"]
    EXP --> GR["graphs.py<br/>growth RGG, G_F"]
    EXP --> ROB["robustness.py<br/>exact r-, (r,s)-robustness"]
    EXP --> SIM["simulate.py<br/>one run"]
    SIM --> CH["channel.py<br/>delay buffer + schedules"]
    SIM --> ATK["attacks.py"]
    SIM --> DYN["dynamics.py<br/>W-MSR trim + update"]
    SIM --> MET["metrics.py<br/>D(k), T_eps, rho-hat"]
    EXP --> RES[("results/<name>/*.jsonl")]
    RES --> ANA["analysis.py<br/>tables, beta fits, paper comparison"]
    ANA --> REP["summary.md / comparison_with_paper.md"]
```

Details: [`docs/architecture.md`](docs/architecture.md).

## Repository structure

```plaintext
.
├── src/rdc/                 # the package (standard library only)
│   ├── dynamics.py          # Algorithm 1: trimming and convex update
│   ├── channel.py           # Eq. (1) delay buffer; random / fixed / adversarial (Algorithm 2) schedules
│   ├── attacks.py           # constant, oscillating, polarize, stale replay
│   ├── simulate.py          # one run: metrics D(k), T_eps, violations, excursion, rate fit
│   ├── graphs.py            # r-robust growth RGG (Sec. VI-A) and counterexample G_F (Sec. V-E)
│   ├── robustness.py        # exact r- and (r,s)-robustness by bitmask enumeration
│   ├── theory.py            # Theorem 2 horizon and rate bound
│   ├── config.py            # TOML -> validated dataclasses
│   ├── experiments.py       # run families, multiprocessing, result files
│   ├── analysis.py          # tables, OLS beta fits, comparison with reported values
│   └── cli.py               # `rdc` command
├── configs/                 # paper.toml (full protocol), smoke.toml (seconds)
├── reference/               # values printed in the paper (for comparison only)
├── results/paper/           # summary of the local full reproduction
├── tests/                   # unit / integration / smoke (162 tests)
└── docs/                    # architecture, setup, experiments, evaluation, ...
```

## Installation

Requires Python 3.11 or newer. The package has **no runtime dependencies**.

```bash
git clone <this-repo> resilient-delayed-consensus
cd resilient-delayed-consensus
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"            # dev extra = pytest + ruff
```

Full instructions: [`docs/setup.md`](docs/setup.md).

## Quick start

```bash
# one simulation: stale replay + polarizing scheduler, tau = 5, on certified graph seed 0
rdc simulate --tau 5 --schedule adversarial --attack replay --seed 0

# the counterexample: scheduled delays freeze D(k) at 10
rdc simulate --graph counterexample --tau 1 --schedule adversarial --attack polarize --max-steps 500

# Theorem 2 rate bound (|N| = 18, d_max = 13)
rdc bound

# exact robustness certificate of a 20-node graph (about 5 s; exhaustive over 2^20 subsets)
rdc certify --n 20 --seed 0
```

Without installing, use `PYTHONPATH=src python -m rdc ...`.

## Smoke test

```bash
rdc run --config configs/smoke.toml --out results/smoke     # ~5 s
rdc analyze --results results/smoke
pytest -m "not slow"                                        # ~10 s
```

The smoke configuration uses one seed and short budgets. Its numbers are **not** the paper's results.

## Reproducing the paper ("training" equivalent)

```bash
rdc run --config configs/paper.toml --out results/paper_full      # ~3-5 min on 14 threads
rdc analyze --results results/paper_full --reference reference/paper_reported.json
```

This regenerates all 1,006 runs and the ten exact certificates, writes `summary.md`, and compares every reported table value with the local result. Details: [`docs/experiments.md`](docs/experiments.md) and [`docs/reproducibility.md`](docs/reproducibility.md).

## Evaluation and single runs ("inference" equivalent)

* Metrics, estimators, and baselines: [`docs/evaluation.md`](docs/evaluation.md).
* Single simulations, traces, and using the rule in your own code: [`docs/simulation.md`](docs/simulation.md).

```python
from rdc import simulate, SimulationConfig
from rdc.graphs import place_instance, scaled_radius

graph, adversaries, x0 = place_instance(n=20, f=2, seed=0, radius=scaled_radius(20))
cfg = SimulationConfig(f=2, tau=5, schedule="adversarial", attack="replay", max_steps=40000, seed=0)
result = simulate(graph.neighbors, adversaries, x0, cfg)
print(result.t_conv, result.viol, result.rate)
```

## Configuration

All research-critical parameters live in TOML files (`configs/`). The only environment variable is `RDC_WORKERS` (process count; see [`.env.example`](.env.example)). Each section of `configs/paper.toml` is documented inline.

## Datasets

None. All inputs are generated from seeds: node positions and delays from `seed`, adversary placement and initial states from `1000 + seed`. See [`docs/reproducibility.md`](docs/reproducibility.md).

## Limitations

Inherited from the paper:

* Scalar states, synchronous update instants, known bound `F`, bounded delays, no packet loss.
* The experiments use undirected graphs, although the theory allows directed ones.
* The polarizing scheduler is a heuristic, not a worst-case schedule.
* Exact certification is exponential: `N <= 24` here; larger graphs rely on the construction certificate.

Of this implementation:

* Pure Python (about 0.2–0.6 ms per step at `N = 20`).
* No API or deployment layer, because the paper defines none.
* Strict robustness is checked only for a given removal set, not certified over all `F`-local sets.

Full list: [`IMPLEMENTATION_STATUS.md`](IMPLEMENTATION_STATUS.md) and [`docs/assumptions.md`](docs/assumptions.md).

## Paper traceability

[`docs/paper_implementation_mapping.md`](docs/paper_implementation_mapping.md) maps every section, equation, algorithm, table, and figure of the paper to the code that implements it.

## Citation

```bibtex
@misc{rdc2026,
  title  = {Resilient Consensus Under Time-Varying Delays and Adversarial Agents:
            Safety, Rates, and Delay-Induced Equivocation},
  author = {{Anonymous Author(s)}},
  year   = {2026},
  note   = {Manuscript under review. Software: resilient-delayed-consensus v1.0.0}
}
```

See also [`CITATION.cff`](CITATION.cff). Author names will be added after review.

## License

MIT; see [`LICENSE`](LICENSE).
