"""Turn raw results into the statistics and tables reported in the paper.

The estimators follow the analysis scripts that produced the paper:

* Table III: mean and sample standard deviation of ``T_eps`` per (attack, schedule, tau).
* Table IV / Fig. 6: median time constant ``t_c = -1/ln(rho_hat)`` per (schedule, tau),
  reported rate ``exp(-1/median t_c)``, and the exponent ``beta`` from an OLS fit of
  ``log t_c`` on ``log(tau + 1)`` over all runs of a schedule, with its OLS standard
  error and ``R^2``.
* Table V: counterexample outcome (``None`` = never below ``eps``).
* Table VI: converged runs, summed hull violations, and maximum excursion per F-hat.
* Table VII: mean and standard deviation of ``T_eps`` and mean milliseconds per step.

Everything is computed from the files written by :mod:`rdc.experiments`; no
number is typed in by hand.
"""

from __future__ import annotations

import json
import math
import statistics as st
from collections import defaultdict
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from rdc.theory import rate_bound

ATTACK_ORDER = ["constant", "oscillating", "polarize", "replay"]
SCHEDULE_ORDER = ["random", "fixed", "adversarial"]
ATTACK_LABEL = {"constant": "Constant", "oscillating": "Oscillating", "polarize": "Polarize", "replay": "Stale replay"}


# ------------------------------------------------------------------ loading
def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_results(results_dir: str | Path) -> dict[str, Any]:
    d = Path(results_dir)
    if not d.is_dir():
        raise FileNotFoundError(f"results directory not found: {d}")

    def read_json(name: str) -> Any:
        p = d / name
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None

    return {
        "runs": read_jsonl(d / "runs.jsonl"),
        "counterexample": read_jsonl(d / "counterexample.jsonl"),
        "trajectories": read_jsonl(d / "trajectories.jsonl"),
        "certification": read_json("certification.json") or [],
        "counterexample_graph": read_json("counterexample_graph.json"),
        "metadata": read_json("metadata.json") or {},
    }


# ------------------------------------------------------------------ statistics
def mean_std(values: Iterable[float | None]) -> tuple[float, float] | None:
    v = [x for x in values if x is not None]
    if not v:
        return None
    return (float(v[0]), 0.0) if len(v) == 1 else (st.mean(v), st.stdev(v))


def ols(xs: Sequence[float], ys: Sequence[float]) -> dict[str, float]:
    """Slope, intercept, slope standard error, and R^2 of an ordinary least-squares fit."""
    if len(xs) != len(ys) or len(xs) < 3:
        raise ValueError("need at least three paired points")
    mx, my = st.mean(xs), st.mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        raise ValueError("x values are constant")
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / sxx
    intercept = my - slope * mx
    ss_res = sum((y - intercept - slope * x) ** 2 for x, y in zip(xs, ys, strict=True))
    ss_tot = sum((y - my) ** 2 for y in ys)
    se = math.sqrt(ss_res / (len(xs) - 2) / sxx)
    return {"slope": slope, "intercept": intercept, "se": se, "r2": 1 - ss_res / ss_tot if ss_tot else 1.0}


def _tc(rate: float) -> float:
    return -1.0 / math.log(rate)


def summarize(results: dict[str, Any]) -> dict[str, Any]:
    """Compute every statistic reported in the paper's results section."""
    runs = results["runs"]
    grid = [r for r in runs if r["kind"] == "grid"]
    summary: dict[str, Any] = {}

    if grid:
        cells: dict[tuple[str, str, int], list[dict[str, Any]]] = defaultdict(list)
        for r in grid:
            cells[(r["attack"], r["delay"], r["tau"])].append(r)
        taus = sorted({r["tau"] for r in grid})
        summary["taus"] = taus
        summary["safety"] = {
            "runs": len(grid),
            "hull_violations": sum(r["viol"] for r in grid),
            "max_excursion": max(r["excursion"] for r in grid),
            "converged": sum(r["t_conv"] is not None for r in grid),
        }
        summary["table_main"] = {
            f"{a}|{d}|{t}": mean_std(r["t_conv"] for r in cells[(a, d, t)])
            for a in ATTACK_ORDER
            for d in SCHEDULE_ORDER
            for t in taus
            if cells[(a, d, t)]
        }
        summary["median_t_conv"] = {
            f"{d}|{t}": st.median(v)
            for d in SCHEDULE_ORDER
            for t in taus
            if (v := [r["t_conv"] for r in grid if r["delay"] == d and r["tau"] == t and r["t_conv"] is not None])
        }
        rates: dict[str, Any] = {}
        for d in SCHEDULE_ORDER:
            sel = [r for r in grid if r["delay"] == d and r["rate"]]
            if not sel:
                continue
            per_tau = {}
            for t in taus:
                tcs = [_tc(r["rate"]) for r in sel if r["tau"] == t]
                if tcs:
                    med = st.median(tcs)
                    per_tau[t] = {"median_tc": med, "rho": math.exp(-1 / med), "n": len(tcs)}
            entry: dict[str, Any] = {"per_tau": per_tau, "n_runs": len(sel)}
            if len({r["tau"] for r in sel}) >= 2 and len(sel) >= 3:
                fit = ols([math.log(r["tau"] + 1) for r in sel], [math.log(_tc(r["rate"])) for r in sel])
                entry.update(beta=fit["slope"], beta_se=fit["se"], r2=fit["r2"])
            rates[d] = entry
        summary["rates"] = rates
        dmax = [r["dmax"] for r in grid]
        n_normal = grid[0]["n"] - _num_adversaries(results)
        summary["theory_bound"] = {t: rate_bound(n_normal, t, min(dmax)).log10_one_minus_rho for t in taus}
        summary["theory_bound_dmax"] = min(dmax)

    abl = [r for r in runs if r["kind"] == "ablation"]
    if abl:
        by_f: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for r in abl:
            by_f[r["Fhat"]].append(r)
        summary["ablation"] = {
            fh: {
                "converged": sum(r["t_conv"] is not None for r in rr),
                "runs": len(rr),
                "hull_violations": sum(r["viol"] for r in rr),
                "max_excursion": max(r["excursion"] for r in rr),
            }
            for fh, rr in sorted(by_f.items())
        }

    scal = [r for r in runs if r["kind"] == "scal"]
    if scal:
        by_n: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for r in scal:
            by_n[r["n"]].append(r)
        summary["scalability"] = {
            n: {
                "edges": st.mean(r["nedges"] for r in rr),
                "t_conv": {
                    t: mean_std(r["t_conv"] for r in rr if r["tau"] == t) for t in sorted({r["tau"] for r in rr})
                },
                "ms_per_step": st.mean(r["wall"] / r["steps"] * 1e3 for r in rr if r["steps"]),
                "violations": sum(r["viol"] for r in rr),
                "converged": sum(r["t_conv"] is not None for r in rr),
                "runs": len(rr),
            }
            for n, rr in sorted(by_n.items())
        }

    cx = results["counterexample"]
    if cx:
        summary["counterexample"] = {
            f"{r['delay']}|{r['attack']}|{r['tau']}": {
                "t_conv": r["t_conv"],
                "D_final": r["D_final"],
                "steps": r["steps"],
                "viol": r["viol"],
            }
            for r in cx
        }
    if results.get("counterexample_graph"):
        summary["counterexample_graph"] = results["counterexample_graph"]
    if results.get("certification"):
        summary["certification"] = results["certification"]
    return summary


def _num_adversaries(results: dict[str, Any]) -> int:
    cfg = results.get("metadata", {}).get("config", {})
    return int(cfg.get("global", {}).get("f", 2))


# ------------------------------------------------------------------ rendering
def _fmt_ms(v: tuple[float, float] | None) -> str:
    if v is None:
        return "--"
    return f"{v[0]:.0f} ± {v[1]:.0f}"


def render_markdown(summary: dict[str, Any]) -> str:
    """Human-readable report of all tables that could be computed."""
    lines = ["# Results summary", "", "Computed by `rdc analyze` from the raw result files.", ""]
    if "safety" in summary:
        s = summary["safety"]
        lines += [
            "## Safety (main grid)",
            "",
            f"- runs: {s['runs']}, converged: {s['converged']}",
            f"- hull violations: {s['hull_violations']}",
            f"- max excursion outside [m(0), M(0)]: {s['max_excursion']:.3g}",
            "",
        ]
    if "table_main" in summary:
        taus = summary["taus"]
        lines += [
            "## Convergence time T_eps (mean ± std)",
            "",
            "| Attack | Schedule | " + " | ".join(f"tau={t}" for t in taus) + " |",
            "|---|---|" + "---|" * len(taus),
        ]
        for a in ATTACK_ORDER:
            for d in SCHEDULE_ORDER:
                row = [summary["table_main"].get(f"{a}|{d}|{t}") for t in taus]
                if any(v is not None for v in row):
                    lines.append(f"| {ATTACK_LABEL[a]} | {d} | " + " | ".join(_fmt_ms(v) for v in row) + " |")
        lines.append("")
    if summary.get("rates"):
        taus = summary["taus"]
        lines += [
            "## Rate scaling",
            "",
            "| Schedule | " + " | ".join(f"rho(tau={t})" for t in taus) + " | beta | R^2 |",
            "|---|" + "---|" * (len(taus) + 2),
        ]
        for d, e in summary["rates"].items():
            rho = [f"{e['per_tau'][t]['rho']:.4f}" if t in e["per_tau"] else "--" for t in taus]
            beta = f"{e['beta']:.2f} ± {e['beta_se']:.2f}" if "beta" in e else "--"
            r2 = f"{e['r2']:.2f}" if "r2" in e else "--"
            lines.append(f"| {d} | " + " | ".join(rho) + f" | {beta} | {r2} |")
        lines += ["", "Median time constant t_c:", ""]
        for d, e in summary["rates"].items():
            pts = ", ".join(f"tau+1={t + 1}: {v['median_tc']:.1f}" for t, v in e["per_tau"].items())
            lines.append(f"- {d}: {pts}")
        lines.append("")
    if "theory_bound" in summary:
        lines += [f"## Theorem 2 bound (d_max = {summary['theory_bound_dmax']})", ""]
        lines += [f"- tau={t}: log10(1 - rho_th) = {v:.1f}" for t, v in summary["theory_bound"].items()]
        lines.append("")
    if "ablation" in summary:
        lines += [
            "## Ablation over F-hat",
            "",
            "| F-hat | Converged | Hull violations | Max excursion |",
            "|---|---|---|---|",
        ]
        for fh, e in summary["ablation"].items():
            lines.append(
                f"| {fh} | {e['converged']}/{e['runs']} | {e['hull_violations']:,} | {e['max_excursion']:.2f} |"
            )
        lines.append("")
    if "scalability" in summary:
        lines += ["## Scalability", "", "| N | Edges | T_eps by tau | ms/step | violations |", "|---|---|---|---|---|"]
        for n, e in summary["scalability"].items():
            tc = "; ".join(f"tau={t}: {_fmt_ms(v)}" for t, v in e["t_conv"].items())
            lines.append(f"| {n} | {e['edges']:.0f} | {tc} | {e['ms_per_step']:.2f} | {e['violations']} |")
        lines.append("")
    if "counterexample" in summary:
        lines += ["## Counterexample G_F", "", "| Schedule | Attack | tau | T_eps | D_final |", "|---|---|---|---|---|"]
        for key, e in summary["counterexample"].items():
            d, a, t = key.split("|")
            tc = "never" if e["t_conv"] is None else str(e["t_conv"])
            lines.append(f"| {d} | {a} | {t} | {tc} | {e['D_final']:.3g} |")
        lines.append("")
    if "counterexample_graph" in summary:
        lines += [
            "## Counterexample graph properties",
            "",
            "```json",
            json.dumps(summary["counterexample_graph"], indent=2),
            "```",
            "",
        ]
    if "certification" in summary:
        lines += [
            "## Exact certification",
            "",
            "| seed | robust | not robust at r+1 | dmin | dmax | edges | s |",
            "|---|---|---|---|---|---|---|",
        ]
        for c in summary["certification"]:
            r = c["r"]
            lines.append(
                f"| {c['seed']} | {c[f'r{r}']} | {not c[f'r{r + 1}']} | {c['dmin']} | {c['dmax']} | "
                f"{c['nedges']} | {c['seconds']:.1f} |"
            )
        lines.append("")
    return "\n".join(lines)


# ------------------------------------------------------------------ paper comparison
def compare_with_paper(summary: dict[str, Any], reference: dict[str, Any]) -> list[dict[str, Any]]:
    """Compare locally computed values with the values printed in the paper.

    Integers are compared after the same rounding the paper uses. Wall-clock
    timings are hardware dependent and are not compared.
    """
    rows: list[dict[str, Any]] = []

    def add(item: str, reported: Any, local: Any) -> None:
        rows.append({"item": item, "reported": reported, "local": local, "match": reported == local})

    for key, rep in reference.get("table_main", {}).items():
        v = summary.get("table_main", {}).get(key)
        add(f"Table III {key}", rep, None if v is None else [round(v[0]), round(v[1])])
    for d, rep in reference.get("rates", {}).items():
        e = summary.get("rates", {}).get(d, {})
        for t, rho in rep.get("rho", {}).items():
            local = e.get("per_tau", {}).get(int(t), {}).get("rho")
            digits = len(str(rho).split(".")[1])
            add(f"Table IV rho {d} tau={t}", rho, None if local is None else round(local, digits))
        if "beta" in rep:
            add(
                f"Table IV beta {d}",
                rep["beta"],
                None if "beta" not in e else [round(e["beta"], 2), round(e["beta_se"], 2)],
            )
            add(f"Table IV R^2 {d}", rep["r2"], None if "r2" not in e else round(e["r2"], 2))
    for key, rep in reference.get("median_t_conv", {}).items():
        local = summary.get("median_t_conv", {}).get(key)
        add(f"median T_eps {key}", rep, None if local is None else round(local))
    for fh, rep in reference.get("ablation", {}).items():
        e = summary.get("ablation", {}).get(int(fh))
        add(
            f"Table VI F-hat={fh}",
            rep,
            None if e is None else [e["converged"], e["hull_violations"], round(e["max_excursion"], 2)],
        )
    for n, rep in reference.get("scalability", {}).items():
        e = summary.get("scalability", {}).get(int(n))
        if e is None:
            add(f"Table VII N={n}", rep, None)
            continue
        local = {"edges": round(e["edges"])}
        for t, v in e["t_conv"].items():
            local[f"tau{t}"] = None if v is None else [round(v[0]), round(v[1])]
        add(f"Table VII N={n}", rep, local)
    if "safety" in reference:
        s = summary.get("safety")
        add(
            "Safety (violations, converged)",
            reference["safety"],
            None if s is None else [s["hull_violations"], s["converged"]],
        )
    # Table V merges the oscillating and polarizing hubs into a range [lo, hi];
    # null means D(k) stayed at 10 (never below eps).
    cx = summary.get("counterexample", {})
    for key, rep in reference.get("counterexample_malicious", {}).items():
        d, t = key.split("|")
        vals = [cx.get(f"{d}|{a}|{t}", {}).get("t_conv") for a in ("oscillating", "polarize")]
        if not all(f"{d}|{a}|{t}" in cx for a in ("oscillating", "polarize")):
            local: Any = "not run"
        elif any(v is None for v in vals):
            local = None if all(v is None for v in vals) else vals
        else:
            local = [min(vals), max(vals)]
        add(f"Table V malicious {key}", rep, local)
    for key, rep in reference.get("counterexample_byzantine", {}).items():
        d, t = key.split("|")
        e = cx.get(f"{d}|replay|{t}")
        add(f"Table V Byzantine {key}", rep, "not run" if e is None else e["t_conv"])
    return rows


def render_comparison(rows: list[dict[str, Any]]) -> str:
    matched = sum(r["match"] for r in rows)
    lines = [
        "# Comparison with values reported in the paper",
        "",
        f"{matched}/{len(rows)} items match exactly (after the paper's rounding).",
        "",
        "| Item | Reported in paper | Computed locally | Match |",
        "|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['item']} | {json.dumps(r['reported'])} | {json.dumps(r['local'])} | "
            f"{'yes' if r['match'] else 'NO'} |"
        )
    return "\n".join(lines) + "\n"
