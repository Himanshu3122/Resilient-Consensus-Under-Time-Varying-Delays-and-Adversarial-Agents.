# Scripts for the Kybernetika revision

Run with `PYTHONPATH=src` from this folder's parent repository. Python standard library only. `OUT` is an output folder, `W` a worker count.

| Script | Paper item |
|---|---|
| `rules.py` | update rules used in the comparison (imported by the others) |
| `baselines.py OUT W`, `summarize_baselines.py`, `baseline_tails.py` | comparison with other rules (about 20 minutes with 8 workers) |
| `peeling_depth.py OUT W`, `bounds_table.py` | peeling depth, guaranteed versus measured rate |
| `check_theorem_steps.py` | numerical check of the steps of the rate proof |
| `counterexample_initialization.py OUT`, `table_g2.py OUT` | initialization and partial delay control |
| `exponents.py GRID OUT_JSON` | exponents with and without tau = 0, per attack |
| `unconverged_runs.py RESULTS OUT W` | deadlock versus slow convergence in the ablation |
