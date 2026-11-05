"""Command-line interface: ``rdc <command>`` or ``python -m rdc <command>``."""

from __future__ import annotations

import argparse
import csv
import json
import logging
import sys
from pathlib import Path

from rdc import __version__
from rdc.analysis import compare_with_paper, load_results, render_comparison, render_markdown, summarize
from rdc.attacks import Attack
from rdc.channel import Schedule
from rdc.config import ConfigError, load_config
from rdc.experiments import FAMILIES, counterexample_properties, run_experiments
from rdc.graphs import place_instance, scaled_radius, two_cluster_graph
from rdc.robustness import MAX_EXACT_NODES, certify
from rdc.simulate import SimulationConfig, simulate
from rdc.theory import rate_bound

log = logging.getLogger("rdc")


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )


# ------------------------------------------------------------------ commands
def cmd_validate(args: argparse.Namespace) -> int:
    cfg = load_config(args.config)
    print(json.dumps(cfg.to_dict(), indent=2))
    log.info("configuration %s is valid", args.config)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    cfg = load_config(args.config)
    families = args.families.split(",") if args.families else None
    out = Path(args.out) if args.out else Path("results") / cfg.name
    meta = run_experiments(cfg, out, families=families, workers=args.workers)
    log.info("finished %s in %.1fs; results in %s", cfg.name, meta["total_seconds"], out)
    return 0


def cmd_analyze(args: argparse.Namespace) -> int:
    results_dir = Path(args.results)
    summary = summarize(load_results(results_dir))
    (results_dir / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    report = render_markdown(summary)
    (results_dir / "summary.md").write_text(report, encoding="utf-8")
    print(report)
    if args.reference:
        reference = json.loads(Path(args.reference).read_text(encoding="utf-8"))
        rows = compare_with_paper(summary, reference)
        text = render_comparison(rows)
        (results_dir / "comparison_with_paper.md").write_text(text, encoding="utf-8")
        print(text)
    log.info("wrote summary.json and summary.md to %s", results_dir)
    return 0


def cmd_simulate(args: argparse.Namespace) -> int:
    if args.graph == "rgg":
        radius = scaled_radius(args.n)
        graph, adversaries, x0 = place_instance(args.n, args.f, args.seed, radius)
    else:
        a = 2 * args.f + 1
        graph, adversaries = two_cluster_graph(a, args.f)
        x0 = [10.0] * a + [0.0] * a + [0.0] * args.f
    cfg = SimulationConfig(
        f=args.f,
        tau=args.tau,
        schedule=args.schedule,
        attack=args.attack,
        f_hat=args.f_hat,
        max_steps=args.max_steps,
        seed=args.seed,
    )
    result = simulate(graph.neighbors, adversaries, x0, cfg, record=bool(args.trace))
    if args.trace:
        path = Path(args.trace)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["k", "D"])
            writer.writerows(enumerate(result.D or []))
        log.info("wrote D(k) trace to %s", path)
    out = result.to_dict()
    out.pop("D", None)
    out.update(graph=args.graph, n=graph.n, edges=graph.num_edges, adversaries=list(adversaries))
    print(json.dumps(out, indent=2))
    return 0


def cmd_certify(args: argparse.Namespace) -> int:
    if args.counterexample:
        print(json.dumps(counterexample_properties(2 * args.f + 1, args.f), indent=2))
        return 0
    if args.n > MAX_EXACT_NODES:
        raise ConfigError(f"exact certification supports at most {MAX_EXACT_NODES} nodes")
    graph, _, _ = place_instance(args.n, args.f, args.seed, scaled_radius(args.n))
    print(json.dumps(certify(graph, 2 * args.f + 1), indent=2))
    return 0


def cmd_bound(args: argparse.Namespace) -> int:
    rows = [rate_bound(args.num_normal, t, args.dmax) for t in args.taus]
    for b in rows:
        print(f"tau={b.tau:>3}  H={b.horizon:>5}  alpha={b.alpha:.4f}  log10(1-rho_th)={b.log10_one_minus_rho:.1f}")
    return 0


# ------------------------------------------------------------------ parser
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="rdc", description="Timestamp-free resilient consensus under delays.")
    p.add_argument("--version", action="version", version=f"rdc {__version__}")
    p.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("validate-config", help="load and validate a TOML configuration")
    s.add_argument("--config", required=True)
    s.set_defaults(func=cmd_validate)

    s = sub.add_parser("run", help="run the experiment families of a configuration")
    s.add_argument("--config", required=True)
    s.add_argument("--out", help="output directory (default: results/<meta.name>)")
    s.add_argument("--families", help=f"comma-separated subset of {','.join(FAMILIES)}")
    s.add_argument("--workers", type=int, help="process count (default: config or RDC_WORKERS or CPU count)")
    s.set_defaults(func=cmd_run)

    s = sub.add_parser("analyze", help="compute tables from a results directory")
    s.add_argument("--results", required=True)
    s.add_argument("--reference", help="JSON of values reported in the paper (reference/paper_reported.json)")
    s.set_defaults(func=cmd_analyze)

    s = sub.add_parser("simulate", help="run a single simulation and print its metrics")
    s.add_argument("--graph", choices=["rgg", "counterexample"], default="rgg")
    s.add_argument("--n", type=int, default=20, help="agents (rgg only)")
    s.add_argument("--f", type=int, default=2)
    s.add_argument("--f-hat", type=int, default=None)
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--tau", type=int, default=5)
    s.add_argument("--schedule", choices=[x.value for x in Schedule], default="adversarial")
    s.add_argument("--attack", choices=[x.value for x in Attack], default="replay")
    s.add_argument("--max-steps", type=int, default=40000)
    s.add_argument("--trace", help="write the D(k) trace to this CSV file")
    s.set_defaults(func=cmd_simulate)

    s = sub.add_parser("certify", help="exact robustness certificate of a graph")
    s.add_argument("--n", type=int, default=20)
    s.add_argument("--f", type=int, default=2)
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--counterexample", action="store_true", help="certify G_F instead of a geometric graph")
    s.set_defaults(func=cmd_certify)

    s = sub.add_parser("bound", help="evaluate the Theorem 2 rate bound")
    s.add_argument("--num-normal", type=int, default=18)
    s.add_argument("--dmax", type=int, default=13)
    s.add_argument("--taus", type=int, nargs="+", default=[0, 2, 5, 10, 20])
    s.set_defaults(func=cmd_bound)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    _setup_logging(args.verbose)
    try:
        return int(args.func(args))
    except (ConfigError, ValueError, FileNotFoundError) as exc:
        log.error("%s", exc)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
