"""Revision analysis: graph-clustered bootstrap CIs for beta, second graph set, Table III dispersion, graph diameters.

Inputs: the seeds 0-9 grid (original results.json, or runs.jsonl from `rdc run --config configs/paper.toml`)
and the seeds 10-19 grid (runs.jsonl from `rdc run --config configs/second_graph_set.toml --families grid`).
"""

import json
import math
import random
import statistics as st
import sys
from collections import deque

from rdc.graphs import place_instance, scaled_radius


def load_grid(path):
    """Grid runs from either the original results.json or an rdc runs.jsonl."""
    if path.endswith(".jsonl"):
        runs = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    else:
        runs = json.load(open(path, encoding="utf-8"))["runs"]
    return [r for r in runs if r["kind"] == "grid"]


orig = load_grid(sys.argv[1])
new = load_grid(sys.argv[2])


def beta(runs):
    xs = [math.log(r["tau"] + 1) for r in runs if r["rate"]]
    ys = [math.log(-1 / math.log(r["rate"])) for r in runs if r["rate"]]
    mx, my = st.mean(xs), st.mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    res = sum((y - my - b * (x - mx)) ** 2 for x, y in zip(xs, ys))
    tot = sum((y - my) ** 2 for y in ys)
    return b, math.sqrt(res / (len(xs) - 2) / sxx), 1 - res / tot


def boot_ci(runs, reps=2000, seed=12345):
    rng = random.Random(seed)
    by_seed = {}
    for r in runs:
        by_seed.setdefault(r["seed"], []).append(r)
    seeds = sorted(by_seed)
    bs = []
    for _ in range(reps):
        sample = [r for s in (rng.choice(seeds) for _ in seeds) for r in by_seed[s]]
        bs.append(beta(sample)[0])
    bs.sort()
    return bs[int(0.025 * reps)], bs[int(0.975 * reps) - 1]


out = {}
for d in ("random", "adversarial", "fixed"):
    o = [r for r in orig if r["delay"] == d]
    nw = [r for r in new if r["delay"] == d]
    b, se, r2 = beta(o)
    lo, hi = boot_ci(o)
    b2, se2, r22 = beta(nw)
    lo2, hi2 = boot_ci(nw)
    out[d] = {
        "beta": round(b, 3),
        "ols_se": round(se, 3),
        "r2": round(r2, 2),
        "boot95": [round(lo, 2), round(hi, 2)],
        "second_set_beta": round(b2, 3),
        "second_set_ols_se": round(se2, 3),
        "second_set_r2": round(r22, 2),
        "second_set_boot95": [round(lo2, 2), round(hi2, 2)],
    }

cells = {}
for r in orig:
    cells.setdefault((r["attack"], r["delay"], r["tau"]), []).append(r["t_conv"])
ms = [(st.mean(v), st.stdev(v)) for v in cells.values()]
out["table3_cells"] = len(ms)
out["table3_std_gt_mean"] = sum(s > m for m, s in ms)
out["median_tau20"] = {
    d: st.median([r["t_conv"] for r in orig if r["delay"] == d and r["tau"] == 20])
    for d in ("random", "adversarial", "fixed")
}
out["median_tau20_second_set"] = {
    d: st.median([r["t_conv"] for r in new if r["delay"] == d and r["tau"] == 20])
    for d in ("random", "adversarial", "fixed")
}
out["second_set_violations"] = sum(r["viol"] for r in new)
out["second_set_converged"] = f"{sum(r['t_conv'] is not None for r in new)}/{len(new)}"


def diameter(nbrs):
    best = 0
    for s in range(len(nbrs)):
        dist = {s: 0}
        q = deque([s])
        while q:
            u = q.popleft()
            for v in nbrs[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
        best = max(best, max(dist.values()))
    return best


out["diameters"] = {
    n: [diameter(place_instance(n, 2, s, scaled_radius(n))[0].neighbors) for s in range(5)] for n in (20, 40, 80, 160)
}
print(json.dumps(out, indent=1))
