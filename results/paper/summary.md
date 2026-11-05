# Results summary

Computed by `rdc analyze` from the raw result files.

## Safety (main grid)

- runs: 600, converged: 600
- hull violations: 0
- max excursion outside [m(0), M(0)]: 0

## Convergence time T_eps (mean ± std)

| Attack | Schedule | tau=0 | tau=2 | tau=5 | tau=10 | tau=20 |
|---|---|---|---|---|---|---|
| Constant | random | 33 ± 27 | 55 ± 49 | 89 ± 78 | 154 ± 135 | 276 ± 231 |
| Constant | fixed | 33 ± 27 | 98 ± 67 | 378 ± 72 | 1606 ± 286 | 8593 ± 2479 |
| Constant | adversarial | 33 ± 27 | 96 ± 72 | 193 ± 135 | 351 ± 239 | 666 ± 449 |
| Oscillating | random | 29 ± 17 | 50 ± 25 | 83 ± 38 | 136 ± 63 | 246 ± 113 |
| Oscillating | fixed | 29 ± 17 | 86 ± 28 | 374 ± 38 | 1611 ± 375 | 9300 ± 2373 |
| Oscillating | adversarial | 29 ± 17 | 232 ± 286 | 459 ± 547 | 829 ± 979 | 1569 ± 1842 |
| Polarize | random | 30 ± 16 | 50 ± 25 | 79 ± 36 | 131 ± 59 | 231 ± 108 |
| Polarize | fixed | 30 ± 16 | 86 ± 28 | 371 ± 38 | 1590 ± 383 | 9227 ± 2457 |
| Polarize | adversarial | 30 ± 16 | 224 ± 274 | 446 ± 536 | 812 ± 966 | 1537 ± 1822 |
| Stale replay | random | 80 ± 102 | 147 ± 185 | 251 ± 305 | 398 ± 492 | 750 ± 893 |
| Stale replay | fixed | 80 ± 102 | 193 ± 214 | 408 ± 394 | 1100 ± 580 | 4610 ± 1590 |
| Stale replay | adversarial | 80 ± 102 | 209 ± 223 | 414 ± 435 | 750 ± 782 | 1420 ± 1474 |

## Rate scaling

| Schedule | rho(tau=0) | rho(tau=2) | rho(tau=5) | rho(tau=10) | rho(tau=20) | beta | R^2 |
|---|---|---|---|---|---|---|---|
| random | 0.7767 | 0.8549 | 0.9101 | 0.9439 | 0.9681 | 0.68 ± 0.05 | 0.51 |
| fixed | 0.7767 | 0.9201 | 0.9836 | 0.9967 | 0.9995 | 1.99 ± 0.04 | 0.92 |
| adversarial | 0.7767 | 0.9341 | 0.9648 | 0.9803 | 0.9897 | 1.02 ± 0.05 | 0.66 |

Median time constant t_c:

- random: tau+1=1: 4.0, tau+1=3: 6.4, tau+1=6: 10.6, tau+1=11: 17.3, tau+1=21: 30.8
- fixed: tau+1=1: 4.0, tau+1=3: 12.0, tau+1=6: 60.6, tau+1=11: 303.1, tau+1=21: 1898.2
- adversarial: tau+1=1: 4.0, tau+1=3: 14.7, tau+1=6: 27.9, tau+1=11: 50.4, tau+1=21: 96.9

## Theorem 2 bound (d_max = 13)

- tau=0: log10(1 - rho_th) = -22.2
- tau=2: log10(1 - rho_th) = -66.2
- tau=5: log10(1 - rho_th) = -131.9
- tau=10: log10(1 - rho_th) = -241.0
- tau=20: log10(1 - rho_th) = -459.1

## Ablation over F-hat

| F-hat | Converged | Hull violations | Max excursion |
|---|---|---|---|
| 0 | 40/80 | 159,096 | 10.98 |
| 1 | 51/80 | 222,127 | 10.80 |
| 2 | 80/80 | 0 | 0.00 |
| 3 | 69/80 | 0 | 0.00 |

## Scalability

| N | Edges | T_eps by tau | ms/step | violations |
|---|---|---|---|---|
| 20 | 91 | tau=0: 115 ± 142; tau=5: 523 ± 580 | 0.34 | 0 |
| 40 | 195 | tau=0: 162 ± 86; tau=5: 909 ± 455 | 0.85 | 0 |
| 80 | 402 | tau=0: 354 ± 122; tau=5: 2294 ± 677 | 1.86 | 0 |
| 160 | 830 | tau=0: 727 ± 361; tau=5: 5143 ± 2916 | 3.27 | 0 |

## Counterexample G_F

| Schedule | Attack | tau | T_eps | D_final |
|---|---|---|---|---|
| random | polarize | 0 | 28 | 9.68e-07 |
| random | oscillating | 0 | 28 | 9.68e-07 |
| random | replay | 0 | never | 10 |
| fixed | polarize | 0 | 28 | 9.68e-07 |
| fixed | oscillating | 0 | 28 | 9.68e-07 |
| fixed | replay | 0 | never | 10 |
| adversarial | polarize | 0 | 28 | 9.68e-07 |
| adversarial | oscillating | 0 | 28 | 9.68e-07 |
| adversarial | replay | 0 | never | 10 |
| random | polarize | 1 | 22 | 7.22e-07 |
| random | oscillating | 1 | 22 | 9.06e-07 |
| random | replay | 1 | never | 10 |
| fixed | polarize | 1 | 60 | 9.82e-07 |
| fixed | oscillating | 1 | 60 | 9.82e-07 |
| fixed | replay | 1 | never | 10 |
| adversarial | polarize | 1 | never | 10 |
| adversarial | oscillating | 1 | never | 10 |
| adversarial | replay | 1 | never | 10 |
| random | polarize | 2 | 32 | 9.46e-07 |
| random | oscillating | 2 | 33 | 6.53e-07 |
| random | replay | 2 | never | 10 |
| fixed | polarize | 2 | 55 | 9.73e-07 |
| fixed | oscillating | 2 | 51 | 8.44e-07 |
| fixed | replay | 2 | never | 10 |
| adversarial | polarize | 2 | never | 10 |
| adversarial | oscillating | 2 | never | 10 |
| adversarial | replay | 2 | never | 10 |
| random | polarize | 5 | 48 | 8.81e-07 |
| random | oscillating | 5 | 52 | 8.76e-07 |
| random | replay | 5 | never | 10 |
| fixed | polarize | 5 | 552 | 9.43e-07 |
| fixed | oscillating | 5 | 474 | 9.65e-07 |
| fixed | replay | 5 | never | 10 |
| adversarial | polarize | 5 | never | 10 |
| adversarial | oscillating | 5 | never | 10 |
| adversarial | replay | 5 | never | 10 |

## Counterexample graph properties

```json
{
  "n": 12,
  "nedges": 51,
  "F": 2,
  "rs_3_3": true,
  "r4": true,
  "r5": false,
  "r3_after_removing_hubs": false
}
```

## Exact certification

| seed | robust | not robust at r+1 | dmin | dmax | edges | s |
|---|---|---|---|---|---|---|
| 0 | True | True | 5 | 13 | 91 | 29.2 |
| 1 | True | True | 5 | 15 | 91 | 38.1 |
| 2 | True | True | 5 | 14 | 91 | 38.8 |
| 3 | True | True | 5 | 14 | 92 | 40.2 |
| 4 | True | True | 5 | 13 | 91 | 38.0 |
| 5 | True | True | 5 | 16 | 91 | 39.1 |
| 6 | True | True | 5 | 14 | 92 | 35.1 |
| 7 | True | True | 5 | 17 | 92 | 36.1 |
| 8 | True | True | 5 | 16 | 93 | 38.5 |
| 9 | True | True | 5 | 15 | 91 | 38.6 |
