"""Summaries for the comparison table.  Usage: summarize_baselines.py runs.jsonl OUT_JSON"""
import collections
import json
import statistics as st
import sys

R = [json.loads(x) for x in open(sys.argv[1])]
g = [r for r in R if r["kind"] == "grid"]
print("wmsr identical to rdc:", all(r["identical_to_rdc"] for r in g if r["rule"] == "wmsr"))
out = {}
for t in (5, 20):
    for rule in ("wmsr", "lazy", "stamped", "async", "multihop", "quantized", "linear"):
        row = {}
        for s in ("random", "fixed", "adversarial"):
            c = [r for r in g if (r["rule"], r["tau"], r["sched"]) == (rule, t, s)]
            ok = [r["t_conv"] for r in c if r["t_conv"] is not None]
            row[s] = dict(n=len(c), conv=len(ok), median=st.median([r["t_conv"] or 10**9 for r in c]), viol=sum(r["viol"] for r in c),
                          exc=max(r["excursion"] for r in c), failed=collections.Counter((r["attack"], round(r["D_final"], 3), r["steps"]) for r in c if r["t_conv"] is None).most_common(4))
        out[f"{rule}|{t}"] = row
        print(t, rule, {s: (v["conv"], v["median"], v["viol"], round(v["exc"], 2), v["failed"][:3]) for s, v in row.items()})
print("ratio lazy/wmsr per run tau=20", {s: st.median(b["t_conv"] / a["t_conv"] for a in g for b in g if a["rule"] == "wmsr" and b["rule"] == "lazy" and all(a[k] == b[k] for k in ("seed", "tau", "sched", "attack")) and a["tau"] == 20 and a["sched"] == s) for s in ("random", "fixed", "adversarial")})
g2 = collections.defaultdict(dict)
for r in R:
    if r["kind"] == "g2":
        g2[r["rule"], r["sched"], r["attack"]][r["tau"]] = r["t_conv"] if r["t_conv"] is not None else f">5000 D={r['D_final']:.3g}"
for k in sorted(g2):
    print(k, [g2[k][t] for t in (0, 1, 2, 5)])
json.dump(out, open(sys.argv[2], "w"), indent=1)
