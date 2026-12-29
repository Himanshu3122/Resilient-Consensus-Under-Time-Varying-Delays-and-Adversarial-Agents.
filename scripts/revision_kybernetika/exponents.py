"""Sensitivity of beta in t_c ~ (tau+1)^beta: with/without tau=0, pooled and per attack.
Usage: exponents.py GRID_FILE OUT_JSON   (results.json or runs.jsonl)"""
import json
import math
import random
import statistics as st
import sys


def load(p):
    if p.endswith(".jsonl"):
        r = [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]
    else:
        r = json.load(open(p, encoding="utf-8"))["runs"]
    return [x for x in r if x["kind"] == "grid"]


def beta(runs):
    pts = [(math.log(r["tau"] + 1), math.log(-1 / math.log(r["rate"]))) for r in runs if r["rate"]]
    mx, my = st.mean(p[0] for p in pts), st.mean(p[1] for p in pts)
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    b = sum((x - mx) * (y - my) for x, y in pts) / sxx
    return b, 1 - sum((y - my - b * (x - mx)) ** 2 for x, y in pts) / sum((y - my) ** 2 for _, y in pts), len(pts)


def ci(runs, reps=2000):
    rng = random.Random(12345)
    by = {}
    for r in runs:
        by.setdefault(r["seed"], []).append(r)
    s = sorted(by)
    b = sorted(beta([r for q in (rng.choice(s) for _ in s) for r in by[q]])[0] for _ in range(reps))
    return b[int(.025 * reps)], b[int(.975 * reps) - 1]


runs = load(sys.argv[1])
out = {}
for d in ("random", "adversarial", "fixed"):
    for a in ("all", "constant", "oscillating", "polarize", "replay"):
        for z in (True, False):
            r = [x for x in runs if x["delay"] == d and a in ("all", x["attack"]) and (z or x["tau"] > 0)]
            b, r2, n = beta(r)
            lo, hi = ci(r)
            out[f"{d}|{a}|{'with' if z else 'without'}0"] = [round(v, 4) for v in (b, lo, hi, r2)] + [n]
        m = {t: st.median(-1 / math.log(x["rate"]) for x in runs if x["delay"] == d and a in ("all", x["attack"]) and x["tau"] == t and x["rate"]) for t in (0, 2, 5, 10, 20)}
        out[f"{d}|{a}|local"] = [round(math.log(m[v] / m[u]) / math.log((v + 1) / (u + 1)), 2) for u, v in ((0, 2), (2, 5), (5, 10), (10, 20))]
json.dump(out, open(sys.argv[2], "w"), indent=1)
for k, v in out.items():
    print(k, v)
