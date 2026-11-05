# Reproducibility

Two levels of reproducibility apply, and they are kept separate.

| Level | Meaning | Status |
|---|---|---|
| **Software pipeline** | The code installs, runs, and produces the expected files and tables | Validated by 162 tests and the smoke configuration |
| **Scientific results** | The numbers printed in the paper come out of the code | Validated by a local full run: 118/118 reported values match, and raw records are bit-identical to the original research code |

## Reproduce the paper

```bash
pip install -e .
rdc run --config configs/paper.toml --out results/paper_full        # 3-5 min on 14 threads
rdc analyze --results results/paper_full --reference reference/paper_reported.json
```

Then open `results/paper_full/comparison_with_paper.md`. Every row should read `yes`.

## Why the results are deterministic

* All randomness comes from `random.Random` instances with explicit seeds (`seed`, `1000 + seed`, `delay_seed = 3`).
* Results are mapped in job order, so the worker count does not change any output (tested).
* Neighbor-list order, which fixes the order of random delay draws, comes from set iteration over integer tuples. That order is deterministic and independent of `PYTHONHASHSEED`.
* The original research code (`sim/` in the paper's working directory) produced `results.json`. `tests/fixtures/reference_runs.json` stores 78 of its records, and `tests/integration/test_regression_original.py` re-executes them and requires exact equality of every metric.

## What could still differ

| Factor | Effect |
|---|---|
| Python version | `random.Random` streams for `random()`, `randint`, `sample`, and `uniform` have been stable for many releases, but only Python 3.15.1 was validated locally. CI runs the regression tests on 3.11-3.13 |
| Floating-point platform | Summation order is fixed in code; IEEE-754 double arithmetic should give identical results on mainstream platforms. Not tested across CPU architectures |
| Wall-clock timings | Hardware dependent (Table VII ms/step, total runtime). Two local runs measured 0.24-2.41 and 0.34-3.27 ms/step versus 0.62-5.25 in the paper, on a different Python build and load |

## Seeds and instances

| Item | Generator |
|---|---|
| Node positions (unit square) | `Random(seed).random()` × 2N |
| Adversaries | `Random(1000 + seed).sample(range(N), F)` |
| Initial states | the same generator, `uniform(0, 10)` for every node (adversary entries serve as pre-history) |
| Random delays | `Random(seed).randint(0, tau)` per (receiver, in-neighbor, step) |
| Counterexample delays | `Random(3)` |

## Datasets and artifacts

There are no external datasets, pretrained models, or downloads. Everything is generated from the seeds above.

## Environment record

`metadata.json` in every results directory stores the resolved configuration, `rdc` version, Python version, platform string, processor, worker count, and timings. The validation run's record is in `results/paper/metadata.json`.
