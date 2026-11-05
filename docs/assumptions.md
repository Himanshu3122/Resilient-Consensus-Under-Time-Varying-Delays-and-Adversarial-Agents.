# Assumptions

Every decision that the paper does not state explicitly is listed here. Most were resolved by reading the original research code (`sim/` in the paper's working directory), which produced the published numbers. Because the local reproduction matched all 118 reported values, these choices are confirmed to be the ones behind the paper's results, even where the manuscript is silent.

| # | What was missing in the paper | Decision | Why it is reasonable | How to change it |
|---|---|---|---|---|
| A1 | Seeds for adversary placement and initial states | `Random(1000 + seed)`; `sample(range(N), F)` then `uniform(0,10)` for all N nodes | Taken from the original code; required for bit-identical results | `graphs.place_instance` |
| A2 | Seed for random delays | `Random(seed)` per run, one `randint(0, tau)` per (receiver, in-neighbor) in neighbor-list order | Original code | `channel.DelayChannel` |
| A3 | Counterexample delay seed | 3 | Original code; affects only the random schedule | `[counterexample].delay_seed` |
| A4 | "Median" in Algorithm 2 and in the replay attack | Upper median `sorted(x_N)[len//2]` of current normal states; "upper" means `x_i ≥ median` | Original code; with N − F = 18 normal agents this splits 9/9 | `simulate.simulate` |
| A5 | What adversaries send under replay with respect to the channel | Bypass the channel (Byzantine) | Paper Sec. VI-B: "Stale replay is Byzantine, while the first three are malicious and pass through the delay channel" | `attacks.py` / `simulate.py` |
| A6 | Pre-history of malicious adversaries | Their entries of `x(0)` (random in `[0,10]`; 0 for the counterexample hubs) | Matches `x_j(s) = x_j(0)` and the proof's `x_h(s) = 0` | `x0` argument |
| A7 | Minimum number of tail points for the rate fit | More than 5 | Original code; otherwise `rate = null` | `metrics.fit_rate(min_points=...)` |
| A8 | Hull-violation tolerance | `1e-12` | Floating-point noise guard; original code | `simulate.VIOLATION_TOL` |
| A9 | Statistic printed as "±" in Table IV | OLS standard error of the slope | Original `fit.py` | `analysis.ols` |
| A10 | Reported Table IV rate | `exp(-1 / median t_c)` rather than the median of `rho-hat` | Original `fit.py` | `analysis.summarize` |
| A11 | Graph direction | Undirected neighbor lists | All experiments in the paper and the code are undirected; the API accepts in-neighbor lists, so directed graphs can be supplied | `graphs.py` |
| A12 | Maximum size for exact certification | 24 nodes (hard error beyond) | `2^24` subsets is the practical pure-Python limit; the paper certifies N = 20 | `robustness.MAX_EXACT_NODES` |
| A13 | Strict robustness (cited from Yuan and Ishii 2025 in the revised manuscript) | Only "robust after removing a given set" is implemented | Enough to verify the manuscript's statement about `G_F`; a full certifier would need all F-local sets | `robustness.is_r_robust_after_removal` |
| A14 | Configuration format | TOML via `tomllib` | Standard library; no YAML dependency | `config.py` |
| A15 | Process-pool chunking | `chunksize = len(jobs) // (4·workers)` | Load balancing only; results are independent of it (tested) | `experiments._map` |
| A16 | License | MIT | The paper does not specify one; a permissive license suits a research reference implementation. The authors may change it before publication | `LICENSE` |
| A17 | Author information | "Anonymous Author(s)" | The manuscript is under double-blind review | `CITATION.cff`, `pyproject.toml`, `README.md` |

## Discrepancies found between sources

| Topic | Paper / report says | Resolution |
|---|---|---|
| Graph direction | Theory: directed graphs; experiments: not stated | Code and results: undirected. Documented (A11) |
| "Delays chosen by the adversary" | Threat model allows any schedule | Only Algorithm 2 is evaluated; documented as an approximation in the mapping |
| PROJECT_REPORT.md suggests NumPy/Rust, a REST API, and monitoring | Engineering suggestions, not part of the paper | Not implemented: not needed for faithful reproduction, and they would add dependencies. Listed as next steps |
| Wall-clock per step | Paper 0.62-5.25 ms/step | Local 0.24-2.41 and 0.34-3.27 ms/step (two runs); hardware and Python build dependent, not a scientific claim |
