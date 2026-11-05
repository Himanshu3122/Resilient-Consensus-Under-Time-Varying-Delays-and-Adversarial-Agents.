"""Revision analysis (RM-04): how often does the polarizing scheduler split random graphs that are
(F+1,F+1)-robust but NOT (F+1)-strictly robust?  F = 1.

For each such graph and each single-node adversary placement, run the polarizing attack with the
polarizing scheduler (Algorithm 2) for tau in {1, 3}; count runs that fail to reach D < 1e-6
within 20,000 steps. Also record the same for adversary placements that leave a non-(F+1)-robust
normal subgraph (the strict-robustness witness) separately.
"""

import itertools
import json
import random
import sys

from rdc.robustness import induced_masks, is_r_robust, is_rs_robust, to_masks
from rdc.simulate import SimulationConfig, simulate

F = 1
rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
graphs = []
tried = 0
while len(graphs) < 30 and tried < 20000:
    tried += 1
    n = rng.randint(7, 9)
    p = rng.uniform(0.35, 0.75)
    edges = [(i, j) for i in range(n) for j in range(i) if rng.random() < p]
    adj = to_masks(n, edges)
    if not is_rs_robust(adj, n, F + 1, F + 1)[0]:
        continue
    nbr = [{j for j in range(n) if adj[i] >> j & 1} for i in range(n)]
    witness_sets = []
    for size in range(1, n - 1):
        for s in itertools.combinations(range(n), size):
            ss = set(s)
            if any(len(nbr[i] & ss) > F for i in range(n) if i not in ss):
                continue
            keep = [v for v in range(n) if v not in ss]
            if not is_r_robust(induced_masks(adj, keep), len(keep), F + 1):
                witness_sets.append(list(s))
    if witness_sets:
        graphs.append((n, nbr, witness_sets))

stats = {"graphs": len(graphs), "tried": tried, "runs_witness": 0, "fail_witness": 0, "runs_other": 0, "fail_other": 0}
for n, nbr, witness_sets in graphs:
    neighbors = [sorted(v) for v in nbr]
    singletons = {w[0] for w in witness_sets if len(w) == 1}
    for a in range(n):
        for tau in (1, 3):
            x0 = [rng.uniform(0, 10) for _ in range(n)]
            cfg = SimulationConfig(f=F, tau=tau, schedule="adversarial", attack="polarize", max_steps=20000, seed=0)
            r = simulate(neighbors, [a], x0, cfg)
            key = "witness" if a in singletons else "other"
            stats[f"runs_{key}"] += 1
            stats[f"fail_{key}"] += r.D_final >= 1e-6
print(json.dumps(stats))
