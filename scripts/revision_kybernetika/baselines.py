"""Comparison of resilient rules on the ten certified graphs and on G_2.  Usage: baselines.py OUTDIR"""
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

from rules import run

from rdc.graphs import place_instance, scaled_radius, two_cluster_graph
from rdc.simulate import SimulationConfig, simulate

RULES = ["wmsr", "lazy", "stamped", "async", "multihop", "quantized", "linear"]
SCHED = ["random", "fixed", "adversarial"]
ATT = ["constant", "oscillating", "polarize", "replay"]


def job(a):
    kind, rule, s, tau, d, at = a
    t = time.perf_counter()
    if kind == "grid":
        g, adv, x0 = place_instance(20, 2, s, scaled_radius(20))
        o = run(rule, g.neighbors, adv, x0, 2, tau, d, at, seed=s, steps=10000 if rule == "linear" else 40000)
        if rule == "wmsr":  # must equal the published simulator
            c = simulate(g.neighbors, adv, x0, SimulationConfig(f=2, tau=tau, schedule=d, attack=at, max_steps=40000, seed=s))
            o["identical_to_rdc"] = c.t_conv == o["t_conv"] and c.D_final == o["D_final"] and c.viol == o["viol"]
    else:
        g, hubs = two_cluster_graph(5, 2)
        o = run(rule, g.neighbors, hubs, [10.0] * 5 + [0.0] * 5 + [0.0] * 2, 2, tau, d, at, seed=3, steps=5000)
    o.update(kind=kind, rule=rule, seed=s, tau=tau, sched=d, attack=at, wall=time.perf_counter() - t)
    return o


if __name__ == "__main__":
    out = Path(sys.argv[1])
    jobs = [("grid", r, s, t, d, a) for t in (20, 5) for r in RULES for d in SCHED for a in ATT for s in range(10)
            ]
    jobs += [("g2", r, 3, t, d, a) for r in RULES for t in (0, 1, 2, 5) for d in SCHED for a in ATT[1:]]
    t0 = time.time()
    with Pool(int(sys.argv[2])) as p, (out / "runs.jsonl").open("w") as fh:
        for i, o in enumerate(p.imap_unordered(job, jobs), 1):
            fh.write(json.dumps(o) + "\n")
            if i % 200 == 0:
                fh.flush()
                print(i, len(jobs), round(time.time() - t0), flush=True)
    print("done", len(jobs), round(time.time() - t0))
