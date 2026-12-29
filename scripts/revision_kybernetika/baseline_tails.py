"""Are the baseline runs that miss the threshold slow or deadlocked?  Usage: baseline_tails.py OUT_JSON WORKERS"""
import json
import sys
from multiprocessing import Pool

from rules import run

from rdc.graphs import place_instance, scaled_radius


def job(a):
    rule, sched, s, at = a
    g, adv, x0 = place_instance(20, 2, s, scaled_radius(20))
    o = run(rule, g.neighbors, adv, x0, 2, 20, sched, at, seed=s, steps=40000, record=True)
    D = o["D"]
    return dict(rule=rule, seed=s, attack=at, D={k: D[k] for k in (5000, 10000, 20000, 30000, 40000) if k < len(D)})


if __name__ == "__main__":
    jobs = [("multihop", "fixed", s, a) for s in range(3) for a in ("constant", "oscillating", "polarize", "replay")]
    jobs += [("quantized", "adversarial", s, a) for s in range(4) for a in ("oscillating", "polarize")]
    with Pool(int(sys.argv[2])) as p:
        r = p.map(job, jobs, chunksize=1)
    json.dump(r, open(sys.argv[1], "w"), indent=1)
    for x in r:
        print(x["rule"], x["seed"], x["attack"], {k: round(v, 4) for k, v in x["D"].items()})
