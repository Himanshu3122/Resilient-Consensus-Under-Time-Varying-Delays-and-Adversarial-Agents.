# Analyses added in the manuscript revision

These scripts produce the additional results reported in the revised manuscript (Sections 7.3 and 7.4 of the IJCAS-format version). Run them from the repository root with the package importable (`pip install .` or `PYTHONPATH=src`).

| Script | Manuscript use | Command | Recorded output |
|---|---|---|---|
| `bootstrap_and_replication.py` | Graph-clustered bootstrap 95% CIs for β (Table IV); β, medians, violations on the second graph set; Table III dispersion; graph diameters (Section 7.6) | `python scripts/revision/bootstrap_and_replication.py <original results.json> <second-set runs.jsonl>` | β CIs [0.66, 0.71], [0.98, 1.06], [1.82, 2.14]; second set β 0.69, 0.99, 2.08; 20/60 cells std > mean |
| `strict_robustness_check.py` | Theorem 2 check on graphs that are 2-strictly robust but not 3-robust (F = 1) | `python scripts/revision/strict_robustness_check.py 0` | 6 graphs, 1,248 runs, 1,248 converged, 0 violations |
| `split_frequency.py` | Splits on random (2,2)-robust, non-strictly-robust graphs (F = 1) | `python scripts/revision/split_frequency.py 1` | 30 graphs; 60/122 failures at witness placements, 0/336 elsewhere |
| `own_timing_counterexample.py` | Proposition 1 with hubs that control only their own message timing | `python scripts/revision/own_timing_counterexample.py` | Window diameter 10.0 after 2,000 steps for (F, τ) = (1,1), (2,1), (2,3), (3,2) |

The second graph set (seeds 10–19) is produced with:

```bash
rdc run --config configs/second_graph_set.toml --families grid,certification --out results/second_graph_set
```

The first argument of `bootstrap_and_replication.py` is the `results.json` written by the original research code. The grid runs in `rdc run --config configs/paper.toml` are record-for-record identical to it (see `SMOKE_TEST_REPORT.md`), and the script reads only the `runs` list with `kind == "grid"`.
