# Results

Experiment outputs are written to `results/<name>/` and are ignored by git, because they can be regenerated from seeds.

`results/paper/` is the exception. It holds the **summary of a local run of the full protocol** (`configs/paper.toml`) executed on 2026-11-05 while building this repository:

| File | Content |
|---|---|
| `summary.md` | All tables computed by `rdc analyze` |
| `comparison_with_paper.md` | Reported value vs. locally computed value for 118 table entries (118/118 match) |
| `certification.json` | Exact 5-robust / not-6-robust certificates of the ten N = 20 graphs |
| `counterexample_graph.json` | Robustness properties of G_2 |
| `metadata.json` | Configuration, Python version, platform, timing |

The raw `runs.jsonl` (about 270 KB) and trajectory files are not committed. Regenerate them with `make reproduce`. Timings in `summary.md` (ms/step) depend on hardware.
