# Architecture

`rdc` is a single Python package with no runtime dependencies. It has three layers: **core dynamics** (what one agent does), **simulation** (one run), and **experiments** (many runs, files, analysis). There is no service, database, or API: the paper describes an algorithm and a simulation study, and none of those components would serve it.

## Module map

```mermaid
flowchart TB
    subgraph Core["Core (paper Sec. III-IV)"]
        DYN["dynamics.py<br/>trim, trim_update"]
        CH["channel.py<br/>DelayChannel, Schedule"]
        ATK["attacks.py<br/>Attack, malicious_broadcast, replay_value"]
    end
    subgraph Analysis_Theory["Graphs and theory (Sec. V)"]
        GR["graphs.py<br/>growth_rgg, two_cluster_graph, place_instance"]
        ROB["robustness.py<br/>is_r_robust, is_rs_robust, is_r_robust_after_removal"]
        TH["theory.py<br/>horizon, rate_bound"]
    end
    SIM["simulate.py<br/>SimulationConfig, simulate, RunResult"]
    MET["metrics.py<br/>window_hull, fit_rate, time_constant"]
    CFG["config.py<br/>TOML -> ExperimentConfig"]
    EXP["experiments.py<br/>job builders, Pool, result files"]
    ANA["analysis.py<br/>summarize, render_markdown, compare_with_paper"]
    CLI["cli.py<br/>rdc ..."]
    SIM --> DYN & CH & ATK & MET
    EXP --> SIM & GR & ROB & CFG
    ANA --> TH
    CLI --> EXP & ANA & SIM & ROB & TH & CFG
```

## One simulation step (`simulate.py`)

The loop mirrors the paper's model (Eq. (1)-(2), Algorithm 1) and the original research code line for line:

1. Read the current state vector `x(k)` from the channel buffer.
2. Compute the upper median of normal states (used by the polarizing scheduler and the replay attack).
3. Malicious attacks write their broadcast for step `k` into the buffer, so it travels through the delay channel.
4. For the adversarial schedule, cache each sender's maximum and minimum over the window `[k - tau, k]`.
5. For each normal agent `i`, collect one value per in-neighbor:
   - from a stale-replay adversary: `M(0)` or `m(0)`, depending on which side of the median `i` is on (Byzantine, bypasses the channel);
   - otherwise: `channel.deliver(j, upper)` according to the schedule.
6. `x_i(k+1) = trim_update(x_i(k), values, f_hat)`.
7. Push `x(k+1)` into the buffer; update the window hull `(M, m)`, count a violation if it expanded, record `D(k+1)`.
8. Stop when `D < tol` or after `max_steps`. Fit `rho-hat` on the tail `tol < D < 0.1`.

## Delay channel (`channel.py`)

A list of `tau + 1` state vectors. `history[0]` is step `k - tau` and `history[-1]` is step `k`. Initially every entry equals `x(0)`, which implements the paper's convention `x_j(s) = x_j(0)` for `s < 0`.

| Schedule | Delivered value | Randomness |
|---|---|---|
| `random` | `history[tau - U{0..tau}][j]` | one `randint` per (link, step), in neighbor-list order |
| `fixed` | `history[0][j]` | none |
| `adversarial` | window max of `j` if the receiver is at or above the median, else window min | none |

## Experiment layer (`experiments.py`)

`run_experiments(cfg, out_dir)` builds job dictionaries for each enabled family, maps them over a `multiprocessing.Pool` (results keep job order, so the output does not depend on the worker count; a test checks this), and writes:

```plaintext
<out_dir>/
├── metadata.json             # config, Python, platform, timings, counts
├── certification.json        # exact certificates (family "certification")
├── runs.jsonl                # grid, ablation, scalability runs
├── counterexample.jsonl
├── counterexample_graph.json # (F+1,F+1), 2F, 2F+1 robustness of G_F, and robustness after removing hubs
└── trajectories.jsonl        # downsampled D(k) traces
```

Each run record uses the field names of the original `results.json` (`t_conv`, `viol`, `rate`, `excursion`, `D_final`, `steps`, `wall`, ...), so the original analysis scripts would also read them.

## Analysis layer (`analysis.py`)

`summarize` recomputes every statistic the paper reports. `compare_with_paper` checks them against `reference/paper_reported.json`, a hand transcription of the paper's tables kept separate from the code. `rdc analyze` writes `summary.json`, `summary.md`, and optionally `comparison_with_paper.md`.

## Determinism

* Graph geometry: `random.Random(seed)`.
* Adversary placement and initial states: `random.Random(1000 + seed)`.
* Random delays: `random.Random(seed)` (counterexample: `delay_seed = 3`).
* Integer-tuple hashing is deterministic, so set iteration order (which fixes neighbor-list order and hence the order of delay draws) does not depend on `PYTHONHASHSEED`.

## What is deliberately absent

| Component | Reason |
|---|---|
| REST API / UI | The paper defines no service; a CLI and a Python API cover all uses |
| Database, message queue, cache | Results are small JSON files; runs are independent |
| GPU / ML frameworks | No learning component; the workload is small, branchy, per-agent arithmetic |
| docker-compose | Single process, no services |
