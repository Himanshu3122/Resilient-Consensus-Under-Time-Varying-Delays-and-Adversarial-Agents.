# Paper-to-implementation mapping

Source of truth: the manuscript `paper/main.tex` (*Resilient Consensus Under Time-Varying Delays and Adversarial Agents: Safety, Rates, and Delay-Induced Equivocation*). Section numbers below refer to the earlier IEEE layout (Roman numerals). The revised manuscript uses the IJCAS class, which numbers sections in Arabic numerals: Sec. V-E corresponds to Section 5.5, Sec. VI-B to 6.2, Sec. VII-B to 7.2, and so on. Figure, table, equation, and algorithm numbers are the same in both layouts. The revision added Definition 2 (strict robustness) and Lemma 3 (robustness of G_F); Theorem 2 now assumes (F+1)-strict robustness, and the analyses added in the revision are in `scripts/revision/`. Engineering guidance came from `PROJECT_REPORT.md`.

Status codes: **A** directly specified by the paper · **B** reasonable engineering inference · **C** approximation · **D** not implementable from the available materials.

## Model and algorithms

| Paper | Concept | Repository | Status | Notes |
|---|---|---|---|---|
| Sec. III, Algorithm 1 | Timestamp-free delayed W-MSR: split into above/equal/below own state, drop `min(F,|U|)` largest and `min(F,|L|)` smallest, keep ties | `dynamics.trim`, `dynamics.trim_update` | A | Equal values always kept |
| Eq. (2), Assumption 1 | Convex update, weights ≥ alpha | `dynamics.trim_update` | A | Uniform weights `1/(1+|R_i|)` as in Sec. VI-C. Non-uniform weights are not exposed (B) |
| Eq. (1) | `y_ij(k) = x_j(k - d_ij(k))`, `0 ≤ d ≤ tau`, pre-history `x(s) = x(0)` | `channel.DelayChannel` | A | |
| Sec. IV-A | F-local model, normal/adversarial partition | `simulate.simulate` (`adversaries` argument) | A | F-local is not enforced, because experiments place exactly F adversaries in total (which implies F-local) |
| Sec. IV-B | Malicious (broadcast through the channel), Byzantine, stale replay | `attacks.py` | A | Stale replay bypasses the channel, as in the paper's implementation and Sec. VI-B ("Stale replay is Byzantine") |
| Sec. VI-B | Constant 20, oscillating 20/−10, polarize max/min, stale replay `M(0)`/`m(0)` by receiver side of the median | `attacks.malicious_broadcast`, `attacks.replay_value` | A | Median = upper median of current normal states (B, taken from the original code) |
| Sec. VI-B | Random, fixed maximal, adversarial schedules | `channel.Schedule` | A | |
| Algorithm 2 | Polarizing scheduler | `channel.DelayChannel.deliver` (`ADVERSARIAL`) | A | Applies to every in-link, including from adversaries |
| Sec. IV-B | Adversary chooses *every* delay (general scheduled-delay threat model) | Only the heuristic of Algorithm 2 | C | The paper evaluates only this heuristic; no worst-case scheduler is specified |

## Analysis quantities

| Paper | Concept | Repository | Status | Notes |
|---|---|---|---|---|
| Eq. (3)-(4) | Window hull `M(k)`, `m(k)`, diameter `D(k)` | `metrics.window_hull`, `simulate` | A | |
| Def. 1 | `r`-robust, `(r,s)`-robust | `robustness.is_r_robust`, `robustness.is_rs_robust` | A | Exact enumeration, N ≤ 24 |
| Lemma 1 | Bracketing | `tests/unit/test_dynamics.py::test_bracketing_lemma_with_f_adversarial_values` | A | Property test, not a proof |
| Theorem 1 | Window-hull safety, also for `F-hat ≥ F` | `viol`, `excursion` metrics; `tests/integration/test_theorems.py` | A | |
| Lemma 2, Theorem 2 | Horizon `H = |N|(tau+1)+tau`, `gamma = 1 - alpha^H/2` | `theory.horizon`, `theory.rate_bound` | A | Reported as `log10(1 - rho_th)` because the values underflow double precision |
| Sec. V-E, Prop. 1 | Counterexample `G_F` (two `(2F+1)`-cliques, `F` cross links per node, `F` hubs), `x_A=10`, `x_B=0`, hubs alternate 10/0 with `x_h(s)=0` for `s<0` | `graphs.two_cluster_graph`, counterexample family | A | Hub pre-history 0 matches the proof and the original code |
| Prop. 1 | `(F+1,F+1)`-robust for `F ≤ 2`, `2F`-robust for `F ≤ 3`, not `(2F+1)`-robust | `experiments.counterexample_properties`, `rdc certify --counterexample` | A | `F ≤ 2` exercised in tests; `F = 3` supported but slow |
| Sec. V-E (after Cor. 1) | `G_F` is not `(F+1)`-strictly robust (remove hubs) | `robustness.is_r_robust_after_removal` | B | Checks the hub removal set only; not a general strict-robustness certifier |

## Experimental protocol (Sec. VI)

| Paper | Item | Repository | Status | Notes |
|---|---|---|---|---|
| Sec. VI-A | Growth construction: sort by distance from center, `K_{2r-1}` seed clique, link within radius or to `r` nearest | `graphs.growth_rgg` | A | |
| Sec. VI-A | Radius `0.35·sqrt(20/N)`, `r = 5` for `F = 2` | `graphs.scaled_radius`, `configs/paper.toml` | A | |
| Sec. VI-A | Exact certification of the ten N = 20 graphs (5-robust, not 6-robust) | `certification` family | A | Reproduced: all ten match |
| Sec. VI-B | N = 20, F = 2, `x(0) ~ U[0,10]`, adversaries random | `graphs.place_instance` | A | Seeds `seed` and `1000+seed` taken from the original code (B) |
| Table II | tau ∈ {0,2,5,10,20}, 10 seeds, stop at `D < 1e-6` or 40,000 steps | `configs/paper.toml` | A | |
| Sec. VI-C | `T_eps` with eps = 1e-3; rate fit over `1e-6 < D < 1e-1`; `t_c = -1/ln rho` | `simulate`, `metrics.fit_rate`, `metrics.time_constant` | A | At least 6 tail points required (B, original code) |
| Sec. VI-C | Hardware: Intel Core Ultra 5 225U, 14-process pool | `metadata.json` records local hardware | A | Timings are not expected to match |
| Sec. VII-D | Counterexample: 5,000 steps | `configs/paper.toml` `[counterexample]` | A | Delay seed 3 from the original code (B) |
| Sec. VII-E | Ablation F-hat ∈ {0,1,2,3}, tau = 5, random + adversarial, 80 runs per row | `[ablation]` | A | |
| Sec. VII-F | Scalability N up to 160, replay + adversarial, 5 seeds | `[scalability]` | A | N > 20 relies on the construction certificate, as in the paper |
| Fig. 5 | Trajectories, seed 0 | `[trajectories]` | A | Plots are not rendered (see below) |

## Results (Sec. VII)

| Paper | Item | Repository | Status | Local outcome |
|---|---|---|---|---|
| Table III | `T_eps` mean ± std | `analysis.summarize` → `table_main` | A | 60/60 cells match |
| Table IV | median rate, `beta`, `R^2` | `analysis.summarize` → `rates` | A | all match |
| Sec. VII-B | medians 28 / 228 / 878 / 8802 | `median_t_conv` | A | match |
| Sec. VII-A | 0 violations, 600/600 converged | `safety` | A | match |
| Table V | counterexample outcomes | `counterexample` | A | 24/24 match |
| Table VI | ablation | `ablation` | A | 4/4 match |
| Table VII | scalability `T_eps`, edges | `scalability` | A | 4/4 match; ms/step hardware dependent |
| Sec. VII-C | `1 - rho_th` from 1e-22 to 1e-459 | `theory_bound` | A | −22.2 … −459.1 |

## Not implemented

| Paper item | Status | Reason |
|---|---|---|
| Figures (pgfplots in the manuscript) | D (by choice) | The data are produced (`trajectories.jsonl`, `summary.json`, `--trace` CSV), but no plotting library is included, to keep zero dependencies. The manuscript's figures are pgfplots code |
| Worst-case delay scheduling | D | The paper defines none; only the heuristic is evaluated |
| Asynchronous updates, packet loss, vector states, directed experiments | D | Outside the paper's model (listed as limitations or future work) |
| Literature comparisons (Table I) | n/a | Qualitative related work, not computed |
