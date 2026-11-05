# Evaluation

## Per-run metrics (`simulate.py`, paper Sec. VI-C)

| Field | Definition | Purpose |
|---|---|---|
| `viol` | number of steps with `M(k+1) > M(k) + 1e-12` or `m(k+1) < m(k) - 1e-12` | Tests Theorem 1; must be 0 when `f_hat >= F` |
| `excursion` | `max_k max_i max(x_i(k) - M(0), m(0) - x_i(k), 0)` over normal agents | Safety as an operator would see it |
| `t_conv` | `T_eps = min{k : D(k) < eps}`, `eps = 1e-3`; `null` if never | Practical convergence time |
| `rate` | `rho-hat = exp(slope)` of least squares of `log D(k)` on `k` over `tol < D(k) < 0.1`; `null` if 5 points or fewer | Asymptotic speed |
| `D_final`, `steps` | final window diameter, steps executed | Stopping diagnostics |
| `wall` | seconds (hardware dependent) | Scalability table |

Here `D(k) = M(k) - m(k)` is the window diameter of Eq. (3)-(4), computed over normal agents and the last `tau + 1` steps.

## Aggregate statistics (`analysis.py`)

| Paper item | Estimator |
|---|---|
| Table III | mean and sample standard deviation of `t_conv` per (attack, schedule, tau) |
| Sec. VII-B medians | median `t_conv` per (schedule, tau) over all attacks |
| Table IV, Fig. 6 | `t_c = -1/ln(rho-hat)`; median `t_c` per (schedule, tau); reported rate `exp(-1/median t_c)` |
| Exponent `beta` | OLS of `log t_c` on `log(tau+1)` over all runs of a schedule; `± ` is the OLS standard error; `R^2` |
| Table V | `t_conv` on G_2 (null = `D(k)` stayed at 10) |
| Table VI | converged/total, summed `viol`, max `excursion` per F-hat |
| Table VII | mean ± std of `t_conv` per (N, tau), mean edges, mean ms/step |
| Sec. VII-C | `log10(1 - rho_th)` of Theorem 2 with `|N| = 18` and the smallest `d_max` in the grid |

**Statistical caveat (inherited from the paper):** the `beta` standard error treats the 200 runs of a schedule as independent although they share 10 graphs, so it understates uncertainty. Standard deviations in Table III often exceed the means; the distributions are heavy-tailed across graphs. The code reproduces the paper's estimators exactly and does not add new ones silently.

## Baselines

| Baseline | How it is run |
|---|---|
| Plain linear consensus | `f_hat = 0` (ablation family), as in the paper's Sec. VIII |
| Under-trimming / over-trimming | `f_hat ∈ {1, 3}` |
| Delay-free W-MSR | `tau = 0` columns |

The paper evaluates no other resilient algorithms. None are implemented here, to avoid presenting results the paper did not report.

## Comparison with the paper

```bash
rdc analyze --results results/paper_full --reference reference/paper_reported.json
```

writes `comparison_with_paper.md` with one row per reported value: reported, local, match. On the validation machine all 118 values matched (`results/paper/comparison_with_paper.md`). Timings are not compared because they depend on hardware.
