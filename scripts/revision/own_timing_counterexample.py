"""Revision analysis (PR-05): Proposition 1 with hubs that control only their OWN outgoing delays.

Normal links use independent random delays in [0, tau] (not adversary-controlled). Each hub
broadcasts 10/0 alternately (pre-history 0) and delivers its latest 10 to cluster A and its
latest 0 to cluster B. Reports the window diameter of normal states after 2,000 steps.
"""

import random

from rdc.dynamics import trim_update
from rdc.graphs import two_cluster_graph

for F, tau in [(1, 1), (2, 1), (2, 3), (3, 2)]:
    a = 2 * F + 1
    g, hubs = two_cluster_graph(a, F)
    hs = set(hubs)
    rng = random.Random(0)
    x0 = [10.0] * a + [0.0] * a + [0.0] * F
    hist = [list(x0) for _ in range(tau + 1)]
    normal = [i for i in range(g.n) if i not in hs]
    for k in range(2000):
        cur = hist[-1]
        for h in hubs:
            cur[h] = 10.0 if k % 2 == 0 else 0.0
        new = list(cur)
        for i in normal:
            vals = []
            for j in g.neighbors[i]:
                if j in hs:
                    window = [hist[s][j] for s in range(tau + 1)]
                    vals.append(max(window) if i < a else min(window))
                else:
                    vals.append(hist[tau - rng.randint(0, tau)][j])
            new[i] = trim_update(cur[i], vals, F)
        hist.pop(0)
        hist.append(new)
    states = [h[i] for h in hist for i in normal]
    print(f"F={F} tau={tau}: window diameter after 2000 steps = {max(states) - min(states)}")
