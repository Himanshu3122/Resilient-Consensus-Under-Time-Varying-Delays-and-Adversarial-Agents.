"""Peeling depth (Definition in Section 3) by exhaustive search over all subsets.

t(S) = number of rounds in which S empties when, in each round, every node with at least F+1
in-neighbors outside the current set leaves it (inf if it gets stuck).
lambda = max over S of min(t(S), t(complement)).  Usage: peeling_depth.py OUTDIR
"""
import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

from rdc.graphs import place_instance, scaled_radius

F = 2
INF = 10**6


def depth(masks, r):
    n = len(masks)
    full = (1 << n) - 1
    t = [0] * (1 << n)
    # subsets in increasing integer order: the peeled set is a proper subset, hence smaller
    for S in range(1, 1 << n):
        out = full & ~S
        P, m = S, S
        while m:
            b = m & -m
            if (masks[b.bit_length() - 1] & out).bit_count() >= r:
                P ^= b
            m ^= b
        t[S] = INF if P == S else min(INF, 1 + t[P])
    return max(min(t[S], t[full ^ S]) for S in range(1 << (n - 1)))


def job(a):
    s, pair = a
    g, adv, _ = place_instance(20, F, s, scaled_radius(20))
    keep = [v for v in range(20) if v not in (pair or adv)]
    pos = {v: i for i, v in enumerate(keep)}
    masks = [sum(1 << pos[u] for u in g.neighbors[v] if u in pos) for v in keep]
    return dict(seed=s, used=pair is None, adv=list(pair or adv), lam=depth(masks, F + 1), dmax=g.max_degree,
                dmax_normal=max(len(g.neighbors[v]) for v in keep))


if __name__ == "__main__":
    jobs = [(s, None) for s in range(10)] + [(s, p) for s in range(10) for p in itertools.combinations(range(20), F)]
    with Pool(int(sys.argv[2])) as p:
        res = p.map(job, jobs, chunksize=8)
    (Path(sys.argv[1]) / "peeling_depth.json").write_text(json.dumps(res))
    for s in range(10):
        r = [x for x in res if x["seed"] == s]
        print(s, "used", [x["lam"] for x in r if x["used"]], "max over pairs", max(x["lam"] for x in r), "dmax", r[0]["dmax"])
