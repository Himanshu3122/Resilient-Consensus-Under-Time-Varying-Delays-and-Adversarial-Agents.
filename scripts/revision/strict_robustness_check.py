"""Revision analysis: does Theorem 2 hold on graphs that are (F+1)-strictly robust but not (2F+1)-robust?

F = 1. Random undirected graphs on n nodes. A graph is (F+1)-strictly robust if, for every F-local
set S (each node outside S has at most F neighbors in S), the subgraph induced by V \\ S is
(F+1)-robust. For every such graph found, every F-local adversary set with at least two normal
agents is simulated under all attacks and schedules.
"""

import itertools
import json
import random
import sys

from rdc.robustness import induced_masks, is_r_robust, to_masks
from rdc.simulate import SimulationConfig, simulate

F = 1
rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
found = []
tried = 0
while len(found) < 6 and tried < 4000:
    tried += 1
    n = rng.randint(7, 9)
    p = rng.uniform(0.45, 0.8)
    edges = [(i, j) for i in range(n) for j in range(i) if rng.random() < p]
    adj = to_masks(n, edges)
    if is_r_robust(adj, n, 2 * F + 1):
        continue  # want graphs that are NOT (2F+1)-robust
    nbr = [{j for j in range(n) if adj[i] >> j & 1} for i in range(n)]
    local_sets = []
    strict = True
    for size in range(0, n - 1):
        for s in itertools.combinations(range(n), size):
            ss = set(s)
            if any(len(nbr[i] & ss) > F for i in range(n) if i not in ss):
                continue
            keep = [v for v in range(n) if v not in ss]
            if not is_r_robust(induced_masks(adj, keep), len(keep), F + 1):
                strict = False
                break
            if size >= 1 and len(keep) >= 2:
                local_sets.append(list(s))
        if not strict:
            break
    if strict:
        found.append((n, edges, nbr, local_sets))

runs = conv = viol = 0
fails = []
for n, edges, nbr, local_sets in found:
    neighbors = [sorted(v) for v in nbr]
    for adv in local_sets:
        for tau in (1, 3):
            for sched in ("random", "fixed", "adversarial"):
                for attack in ("constant", "oscillating", "polarize", "replay"):
                    x0 = [rng.uniform(0, 10) for _ in range(n)]
                    cfg = SimulationConfig(f=F, tau=tau, schedule=sched, attack=attack, max_steps=20000, seed=runs)
                    r = simulate(neighbors, adv, x0, cfg)
                    runs += 1
                    conv += r.D_final < 1e-6
                    viol += r.viol
                    if r.D_final >= 1e-6:
                        fails.append((n, adv, tau, sched, attack, r.D_final))
print(
    json.dumps(
        {
            "graphs_tried": tried,
            "strict_not_3robust_graphs": len(found),
            "graph_sizes": [f[0] for f in found],
            "edges": [len(f[1]) for f in found],
            "runs": runs,
            "converged": conv,
            "hull_violations": viol,
            "failures": fails[:5],
        }
    )
)
