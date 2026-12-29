"""Slow convergence versus deadlock in the runs of the trimming ablation that missed the threshold.
Usage: unconverged_runs.py RESULTS_JSON OUTDIR WORKERS"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

from rules import run

import rdc.dynamics
from rdc.graphs import place_instance, scaled_radius

MARKS = [100, 1000, 10000, 20000, 40000, 80000]


def job(r):
    g, adv, x0 = place_instance(20, 2, r["seed"], scaled_radius(20))
    o = run("wmsr", g.neighbors, adv, x0, r["Fhat"], r["tau"], r["delay"], r["attack"], seed=r["seed"], steps=80000, record=True)
    D = o.pop("D")
    last = next((k for k in range(len(D) - 1, 0, -1) if D[k] != D[k - 1]), 0)
    frozen_nodes = [i for i in range(20) if i not in adv and len(g.neighbors[i]) <= 2 * r["Fhat"]]
    return dict(seed=r["seed"], Fhat=r["Fhat"], sched=r["delay"], attack=r["attack"], D={k: D[k] for k in MARKS if k < len(D)},
                last_change=last, D_final=D[-1], published_D_final=r["D_final"], low_degree_normal=len(frozen_nodes))


if __name__ == "__main__":
    runs = [r for r in json.load(open(sys.argv[1]))["runs"] if r["kind"] == "ablation" and r["t_conv"] is None and r["Fhat"] == 3]
    with Pool(int(sys.argv[3])) as p:
        res = p.map(job, runs, chunksize=1)
    (Path(sys.argv[2]) / "unconverged.json").write_text(json.dumps(res, indent=1))
    for r in res:
        print(r)
