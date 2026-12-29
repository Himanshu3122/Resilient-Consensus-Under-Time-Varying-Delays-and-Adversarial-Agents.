"""Check on trajectories: X_M^l is contained in Phi^l(X_M^0), one extreme set is empty after lambda phases,
and D(k0+H) <= gamma D(k0).  Usage: check_theorem_steps.py"""
import random

from peeling_depth import depth
from rdc.dynamics import trim
from rdc.graphs import place_instance, scaled_radius

checks = bad = 0
ratio = 0.0
for seed in range(4):
    g, adv, x0 = place_instance(20, 2, seed, scaled_radius(20))
    N = [i for i in range(20) if i not in adv]
    pos = {v: i for i, v in enumerate(N)}
    lam = depth([sum(1 << pos[u] for u in g.neighbors[v] if u in pos) for v in N], 3)
    d = max(len(g.neighbors[i]) for i in N)
    for lazy in (False, True):
        for tau in (0, 1, 3, 6):
            for sched in ("random", "extreme"):
                a, b = (1 / (d * (tau + 2)), (tau + 1) / (tau + 2)) if lazy else (1 / (1 + d), 1 / (1 + d))
                H = lam * (tau + 1) + tau
                rng = random.Random(seed)
                X = [list(x0) for _ in range(tau + 1)]
                for k in range(3 * H + 60):
                    cur = X[-1]
                    med = sorted(cur[i] for i in N)[9]
                    new = list(cur)
                    for i in N:
                        w = X[-(tau + 1):]
                        up = cur[i] >= med
                        v = []
                        for j in g.neighbors[i]:
                            if j in adv:  # Byzantine: receiver-specific, polarizing within the hull or far outside
                                v.append(rng.choice([max(cur[q] for q in N) if up else min(cur[q] for q in N), 99.0, -99.0]))
                            else:
                                c = [h[j] for h in w]
                                v.append(rng.choice(c) if sched == "random" else (max(c) if up else min(c)))
                        r = trim(cur[i], v, 2)
                        new[i] = (b * cur[i] + (1 - b) * sum(r) / len(r) if r else cur[i]) if lazy else (cur[i] + sum(r)) / (1 + len(r))
                    X.append(new)
                hull = lambda k: (max(X[s][i] for s in range(k, k + tau + 1) for i in N), min(X[s][i] for s in range(k, k + tau + 1) for i in N))
                for k0 in range(0, len(X) - H - tau - 1, 3):  # state index k0+tau is step k0
                    M0, m0 = hull(k0)
                    D0 = M0 - m0
                    if D0 < 1e-7:
                        break
                    eta = D0 / 2
                    sets = []
                    for l in range(lam + 1):
                        x = X[k0 + tau + l * (tau + 1)]
                        sets.append(({i for i in N if x[i] > M0 - eta}, {i for i in N if x[i] < m0 + eta}))
                        eta *= a * b**tau
                    phi = lambda S: {i for i in S if sum(u in pos and u not in S for u in g.neighbors[i]) <= 2}
                    ok = all(sets[l + 1][q] <= phi(sets[l][q]) for l in range(lam) for q in (0, 1))
                    ok = ok and (not sets[lam][0] or not sets[lam][1])
                    M1, m1 = hull(k0 + H)
                    ok = ok and M1 - m1 <= (1 - 0.5 * a**lam * b ** ((lam + 1) * tau)) * D0 + 1e-12
                    ratio = max(ratio, (M1 - m1) / D0)
                    checks += 1
                    bad += not ok
print("checks", checks, "violations", bad, "largest observed D(k+H)/D(k)", round(ratio, 4))
