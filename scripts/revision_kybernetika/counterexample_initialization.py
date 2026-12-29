"""G_F with hubs that control only their own timing: initialization and partial control.
(a) hub pre-history 0; (b) constant history x_h(s) = x_h(0) for s < 0, hubs alternate 10 and b = 10(1 - alpha);
(c) as (a), but each hub delivery follows the attacker's choice only with probability p, else a uniform delay.
Normal links have independent uniform delays throughout.  Usage: counterexample_initialization.py OUTDIR"""
import json
import random
import statistics as st
import sys
from pathlib import Path

from rdc.dynamics import trim_update
from rdc.graphs import two_cluster_graph


def go(F, tau, constant, p=1.0, steps=2000, seed=0):
    a = 2 * F + 1
    g, hubs = two_cluster_graph(a, F)
    hs = set(hubs)
    low = 10 * (1 - 1 / (1 + 4 * F)) if constant else 0.0
    rng = random.Random(seed)
    x0 = [10.0] * a + [0.0] * a + [10.0 if constant else 0.0] * F
    hist = [list(x0) for _ in range(tau + 1)]
    normal = range(2 * a)
    D = []
    for k in range(steps):
        cur = hist[-1]
        for h in hubs:
            cur[h] = 10.0 if k % 2 == 0 else low
        new = list(cur)
        for i in normal:
            vals = []
            for j in g.neighbors[i]:
                if j in hs and (p >= 1 or rng.random() < p):
                    w = [h[j] for h in hist]
                    vals.append(max(w) if i < a else min(w))
                else:
                    vals.append(hist[tau - rng.randint(0, tau)][j])
            new[i] = trim_update(cur[i], vals, F)
        hist.pop(0)
        hist.append(new)
        s = [h[i] for h in hist for i in normal]
        D.append(max(s) - min(s))
        if D[-1] < 1e-3:
            return k + 1, D[-1], min(D)
    return None, D[-1], min(D)


out = {}
for F, tau in [(1, 1), (2, 1), (2, 3), (3, 2)]:
    out[f"F{F}_tau{tau}"] = dict(prehistory0=go(F, tau, False), constant=go(F, tau, True), bound_10alpha=10 / (1 + 4 * F))
for tau in (1, 5):
    for p in (0, 0.5, 0.8, 0.9, 0.95, 0.99, 1):
        r = [go(2, tau, False, p, 5000, s) for s in range(20)]
        t = [x[0] for x in r]
        out[f"control_tau{tau}_p{p}"] = dict(reached=sum(v is not None for v in t), median=st.median([v or 5001 for v in t]), max=max(v or 5001 for v in t))
(Path(sys.argv[1]) / "initialization.json").write_text(json.dumps(out, indent=1))
for k, v in out.items():
    print(k, v)
