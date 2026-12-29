"""Counterexample table under both hub initializations: 0 or the constant history x_h(s)=x_h(0)=first broadcast.
Usage: table_g2.py OUTDIR"""
import json
import sys
from pathlib import Path

from rules import run

from rdc.graphs import two_cluster_graph

g, hubs = two_cluster_graph(5, 2)
res = []
for init in ("zero", "constant"):
    for at in ("oscillating", "polarize", "replay"):
        first = {"oscillating": 20.0, "polarize": 10.0, "replay": 0.0}[at] if init == "constant" else 0.0
        for d in ("random", "fixed", "adversarial"):
            for tau in (0, 1, 2, 5):
                o = run("wmsr", g.neighbors, hubs, [10.0] * 5 + [0.0] * 5 + [first] * 2, 2, tau, d, at, seed=3, steps=5000, record=True)
                D = o.pop("D")
                o.update(init=init, attack=at, sched=d, tau=tau, last_change=next((k for k in range(len(D) - 1, 0, -1) if abs(D[k] - D[k - 1]) > 1e-12), 0))
                res.append(o)
                print(init, at, d, tau, o["t_conv"], round(o["D_final"], 4), o["last_change"], o["viol"])
(Path(sys.argv[1]) / "table_g2.json").write_text(json.dumps(res))
