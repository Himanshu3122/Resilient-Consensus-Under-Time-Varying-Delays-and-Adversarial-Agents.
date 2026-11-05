# Running experiments

This project has no training stage. Its equivalent is **running the experiment families of a configuration** and then analyzing the results.

## Commands

```bash
rdc validate-config --config configs/paper.toml        # print the resolved configuration
rdc run --config configs/paper.toml --out results/paper_full
rdc run --config configs/paper.toml --families grid,counterexample --out results/partial
rdc analyze --results results/paper_full --reference reference/paper_reported.json
```

## Configurations

| File | Purpose | Runs | Time (14 threads, local) |
|---|---|---|---|
| `configs/paper.toml` | Full protocol of the paper | 1,006 runs + 10 certificates | 197 s and 373 s in two local runs (load dependent) |
| `configs/smoke.toml` | Pipeline check | 37 runs | about 3 s measured |

### Run families (`configs/paper.toml`)

| Family | Paper | Settings | Runs |
|---|---|---|---|
| `certification` | Sec. VI-A | Exact 5- and 6-robustness of the ten N = 20 graphs (about 5 s each alone, about 18 s each when ten run in parallel) | 10 graphs |
| `grid` | Table III, IV; Figs. 5-6 | 4 attacks × 3 schedules × tau ∈ {0,2,5,10,20} × 10 seeds, N = 20, F = 2, 40,000 steps | 600 |
| `ablation` | Table VI | F-hat ∈ {0,1,2,3}, tau = 5, random + adversarial, 4 attacks, 10 seeds | 320 |
| `scalability` | Table VII | N ∈ {20,40,80,160}, tau ∈ {0,5}, replay + adversarial, 5 seeds | 40 |
| `counterexample` | Table V, Fig. 7 | G_2, tau ∈ {0,1,2,5}, 3 schedules, 3 attacks, 5,000 steps, delay seed 3 | 36 |
| `trajectories` | Fig. 5 | seed 0, replay, adversarial + random, 20,000 steps | 10 |

The ablation and scalability families use the same seeded instances as the grid. Scalability graphs larger than N = 20 rely on the construction certificate (exact enumeration is infeasible); this is how the paper did it.

## Outputs

See `docs/architecture.md` for the file layout. `metadata.json` records the full resolved configuration, Python version, platform, worker count, and per-family timings, so a results directory is self-describing.

## Checkpoints

Not applicable: there are no learned parameters. Runs are short and independent, and a full rerun takes minutes. If a run is interrupted, rerun the affected family with `--families`.

## Writing your own configuration

Copy `configs/smoke.toml` and edit it. Unknown keys, unknown attack or schedule names, negative delays, and inconsistent tolerances are rejected with a clear error (`rdc validate-config`). Omitted sections are disabled.
