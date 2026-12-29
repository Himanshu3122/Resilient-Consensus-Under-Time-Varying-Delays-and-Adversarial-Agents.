"""log10(1 - rho_th) on the ten certified graphs: agent-count bound, Theorem (uniform), Corollary (delay-adapted).
Usage: bounds_table.py peeling_depth.json results.json OUT_JSON"""
import json
import math
import statistics as st
import sys

lam = [r for r in json.load(open(sys.argv[1])) if r["used"]]
runs = [r for r in json.load(open(sys.argv[2]))["runs"] if r["kind"] == "grid"]
L = math.log10
out = {}
for tau in (0, 2, 5, 10, 20):
    old, new, lazy = [], [], []
    for r in lam:
        d, l, n = r["dmax_normal"], r["lam"], 18
        H0, H = n * (tau + 1) + tau, l * (tau + 1) + tau
        a = 1 / (1 + d)
        old.append(H0 * L(a) - L(2) - L(H0))
        new.append(H * L(a) - L(2) - L(H))
        b = (tau + 1) / (tau + 2)
        lazy.append(l * L(1 / (d * (tau + 2))) + (l + 1) * tau * L(b) - L(2) - L(H))
    meas = {s: L(1 - st.median(x["rate"] for x in runs if x["delay"] == s and x["tau"] == tau)) for s in ("random", "adversarial", "fixed")}
    out[tau] = dict(old=[min(old), st.median(old), max(old)], new=[min(new), st.median(new), max(new)], lazy=[min(lazy), st.median(lazy), max(lazy)], measured=meas)
    print(tau, {k: [round(x, 1) for x in v] if isinstance(v, list) else {a: round(b, 2) for a, b in v.items()} for k, v in out[tau].items()})
json.dump(out, open(sys.argv[3], "w"), indent=1)
print([(r["seed"], r["lam"], r["dmax_normal"]) for r in lam])
