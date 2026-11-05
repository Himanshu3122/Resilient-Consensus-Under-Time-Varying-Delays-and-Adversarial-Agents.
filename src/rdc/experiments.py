"""Experiment pipeline: build the run list from a config, execute it in parallel, save results.

Run families follow the paper (Sec. VI-VII):

* ``grid``: main grid on certified ``N = 20`` graphs (Table III, Table IV, Figs. 5-6).
* ``ablation``: trimming parameter F-hat (Table VI).
* ``scalability``: ``N`` up to 160 (Table VII).
* ``counterexample``: graph G_F (Table V, Fig. 7).
* ``trajectories``: diameter traces for Fig. 5.
* ``certification``: exact robustness certificates of the ``N = 20`` graphs.

Output layout under ``<out_dir>``::

    metadata.json           config, environment, timing, counts
    runs.jsonl              grid, ablation and scalability runs (one JSON object per line)
    counterexample.jsonl    counterexample runs
    counterexample_graph.json  robustness properties of G_F
    trajectories.jsonl      downsampled D(k) traces
    certification.json      exact robustness certificates
"""

from __future__ import annotations

import json
import logging
import platform
import sys
import time
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from multiprocessing import Pool
from pathlib import Path
from typing import Any

from rdc import __version__
from rdc.config import ExperimentConfig
from rdc.graphs import place_instance, scaled_radius, two_cluster_graph
from rdc.robustness import graph_masks, is_r_robust, is_r_robust_after_removal, is_rs_robust
from rdc.simulate import SimulationConfig, simulate

log = logging.getLogger(__name__)

Job = dict[str, Any]


# ------------------------------------------------------------------ job builders
def grid_jobs(cfg: ExperimentConfig) -> list[Job]:
    g = cfg.global_
    return [
        {
            "kind": "grid",
            "n": g.n,
            "seed": s,
            "tau": t,
            "delay": d,
            "attack": a,
            "Fhat": g.f,
            "max_steps": cfg.grid.max_steps,
        }
        for s in cfg.grid.seeds
        for t in cfg.grid.taus
        for d in cfg.grid.schedules
        for a in cfg.grid.attacks
    ]


def ablation_jobs(cfg: ExperimentConfig) -> list[Job]:
    ab = cfg.ablation
    return [
        {
            "kind": "ablation",
            "n": cfg.global_.n,
            "seed": s,
            "tau": t,
            "delay": d,
            "attack": a,
            "Fhat": fh,
            "max_steps": ab.max_steps,
        }
        for s in ab.seeds
        for fh in ab.f_hats
        for t in ab.taus
        for d in ab.schedules
        for a in ab.attacks
    ]


def scalability_jobs(cfg: ExperimentConfig) -> list[Job]:
    sc = cfg.scalability
    return [
        {
            "kind": "scal",
            "n": n,
            "seed": s,
            "tau": t,
            "delay": d,
            "attack": a,
            "Fhat": cfg.global_.f,
            "max_steps": sc.max_steps,
        }
        for s in sc.seeds
        for n in sc.ns
        for t in sc.taus
        for d in sc.schedules
        for a in sc.attacks
    ]


def counterexample_jobs(cfg: ExperimentConfig) -> list[Job]:
    cx = cfg.counterexample
    return [
        {"a": cx.clique_size, "tau": t, "delay": d, "attack": a, "max_steps": cx.max_steps}
        for t in cx.taus
        for d in cx.schedules
        for a in cx.attacks
    ]


def trajectory_jobs(cfg: ExperimentConfig) -> list[Job]:
    tr = cfg.trajectories
    return [
        {"seed": s, "tau": t, "delay": d, "attack": a, "max_steps": tr.max_steps, "points": tr.points}
        for s in tr.seeds
        for d in tr.schedules
        for a in tr.attacks
        for t in tr.taus
    ]


# ------------------------------------------------------------------ workers
def _sim_config(
    cfg: ExperimentConfig, *, tau: int, delay: str, attack: str, f_hat: int | None, max_steps: int, seed: int
) -> SimulationConfig:
    g = cfg.global_
    return SimulationConfig(
        f=g.f,
        tau=tau,
        schedule=delay,
        attack=attack,
        f_hat=f_hat,
        max_steps=max_steps,
        tol=g.tol,
        eps=g.eps,
        seed=seed,
        adv_hi=g.adv_hi,
        adv_lo=g.adv_lo,
    )


def run_instance_job(cfg: ExperimentConfig, job: Job) -> dict[str, Any]:
    """Grid / ablation / scalability run on a certified geometric instance."""
    g = cfg.global_
    graph, adversaries, x0 = place_instance(
        job["n"], g.f, job["seed"], scaled_radius(job["n"], g.base_radius, g.reference_n)
    )
    sim_cfg = _sim_config(
        cfg,
        tau=job["tau"],
        delay=job["delay"],
        attack=job["attack"],
        f_hat=job["Fhat"],
        max_steps=job["max_steps"],
        seed=job["seed"],
    )
    start = time.perf_counter()
    result = simulate(graph.neighbors, adversaries, x0, sim_cfg).to_dict()
    result["wall"] = time.perf_counter() - start
    result.update({k: job[k] for k in ("kind", "n", "seed", "tau", "delay", "attack", "Fhat")})
    result.update(dmax=graph.max_degree, nedges=graph.num_edges)
    return result


def run_counterexample_job(cfg: ExperimentConfig, job: Job) -> dict[str, Any]:
    cx = cfg.counterexample
    f = cfg.global_.f
    graph, hubs = two_cluster_graph(job["a"], f)
    a = job["a"]
    x0 = [cx.initial_a] * a + [cx.initial_b] * a + [0.0] * f  # hub pre-history x_h(s) = 0
    sim_cfg = _sim_config(
        cfg,
        tau=job["tau"],
        delay=job["delay"],
        attack=job["attack"],
        f_hat=None,
        max_steps=job["max_steps"],
        seed=cx.delay_seed,
    )
    result = simulate(graph.neighbors, hubs, x0, sim_cfg).to_dict()
    result.update({k: job[k] for k in ("a", "tau", "delay", "attack")})
    return result


def run_trajectory_job(cfg: ExperimentConfig, job: Job) -> dict[str, Any]:
    g = cfg.global_
    graph, adversaries, x0 = place_instance(g.n, g.f, job["seed"], scaled_radius(g.n, g.base_radius, g.reference_n))
    sim_cfg = _sim_config(
        cfg,
        tau=job["tau"],
        delay=job["delay"],
        attack=job["attack"],
        f_hat=None,
        max_steps=job["max_steps"],
        seed=job["seed"],
    )
    res = simulate(graph.neighbors, adversaries, x0, sim_cfg, record=True)
    trace = res.D or []
    stride = max(1, len(trace) // job["points"])
    out = res.to_dict()
    out.pop("D", None)
    out.update({k: job[k] for k in ("seed", "tau", "delay", "attack")})
    out["traj"] = [(k, trace[k]) for k in range(len(trace)) if k % stride == 0 or k == len(trace) - 1]
    return out


def run_certification_job(cfg: ExperimentConfig, seed: int) -> dict[str, Any]:
    g = cfg.global_
    r = 2 * g.f + 1
    graph, _, _ = place_instance(g.n, g.f, seed, scaled_radius(g.n, g.base_radius, g.reference_n))
    adj = graph_masks(graph)
    start = time.perf_counter()
    cert = {
        "seed": seed,
        "n": graph.n,
        "r": r,
        f"r{r}": is_r_robust(adj, graph.n, r),
        f"r{r + 1}": is_r_robust(adj, graph.n, r + 1),
        "dmin": graph.min_degree,
        "dmax": graph.max_degree,
        "nedges": graph.num_edges,
    }
    cert["seconds"] = time.perf_counter() - start
    return cert


def counterexample_properties(clique_size: int, f: int) -> dict[str, Any]:
    """Exact robustness properties of G_F (Proposition 1). Cost grows as 3^|V|."""
    graph, hubs = two_cluster_graph(clique_size, f)
    adj = graph_masks(graph)
    n = graph.n
    return {
        "n": n,
        "nedges": graph.num_edges,
        "F": f,
        f"rs_{f + 1}_{f + 1}": is_rs_robust(adj, n, f + 1, f + 1)[0],
        f"r{2 * f}": is_r_robust(adj, n, 2 * f),
        f"r{2 * f + 1}": is_r_robust(adj, n, 2 * f + 1),
        f"r{f + 1}_after_removing_hubs": is_r_robust_after_removal(adj, n, hubs, f + 1),
    }


# Module-level wrappers so that multiprocessing can pickle the worker.
def _dispatch(args: tuple[str, ExperimentConfig, Any]) -> dict[str, Any]:
    family, cfg, payload = args
    if family == "instance":
        return run_instance_job(cfg, payload)
    if family == "counterexample":
        return run_counterexample_job(cfg, payload)
    if family == "trajectory":
        return run_trajectory_job(cfg, payload)
    if family == "certification":
        return run_certification_job(cfg, payload)
    raise ValueError(f"unknown job family {family}")


def _map(family: str, cfg: ExperimentConfig, payloads: list[Any], workers: int) -> list[dict[str, Any]]:
    if not payloads:
        return []
    args = [(family, cfg, p) for p in payloads]
    if workers <= 1 or len(args) == 1:
        return [_dispatch(a) for a in args]
    with Pool(min(workers, len(args))) as pool:
        return pool.map(_dispatch, args, chunksize=max(1, len(args) // (4 * workers)))


def _write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> int:
    count = 0
    with path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec) + "\n")
            count += 1
    return count


FAMILIES = ("certification", "grid", "ablation", "scalability", "counterexample", "trajectories")


def run_experiments(
    cfg: ExperimentConfig,
    out_dir: str | Path,
    families: Iterable[str] | None = None,
    workers: int | None = None,
    progress: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Execute the enabled run families of ``cfg`` and write results to ``out_dir``.

    Returns the metadata dictionary that is also written to ``metadata.json``.
    """
    selected = list(families) if families else list(FAMILIES)
    unknown = set(selected) - set(FAMILIES)
    if unknown:
        raise ValueError(f"unknown families {sorted(unknown)}; choose from {FAMILIES}")
    nworkers = workers if workers is not None else cfg.resolved_workers()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    say = progress or log.info
    t_start = time.time()
    counts: dict[str, int] = {}
    timings: dict[str, float] = {}

    def enabled(name: str) -> bool:
        return name in selected and getattr(cfg, name).enabled

    if enabled("certification"):
        t0 = time.time()
        certs = _map("certification", cfg, list(cfg.certification.seeds), nworkers)
        (out / "certification.json").write_text(json.dumps(certs, indent=2), encoding="utf-8")
        counts["certification"], timings["certification"] = len(certs), time.time() - t0
        say(f"certification: {len(certs)} graphs in {timings['certification']:.1f}s")

    instance_jobs: list[Job] = []
    for name, builder in (("grid", grid_jobs), ("ablation", ablation_jobs), ("scalability", scalability_jobs)):
        if enabled(name):
            jobs = builder(cfg)
            counts[name] = len(jobs)
            instance_jobs.extend(jobs)
    if instance_jobs:
        t0 = time.time()
        runs = _map("instance", cfg, instance_jobs, nworkers)
        _write_jsonl(out / "runs.jsonl", runs)
        timings["instance_runs"] = time.time() - t0
        say(f"grid/ablation/scalability: {len(runs)} runs in {timings['instance_runs']:.1f}s")

    if enabled("counterexample"):
        t0 = time.time()
        cx_runs = _map("counterexample", cfg, counterexample_jobs(cfg), nworkers)
        _write_jsonl(out / "counterexample.jsonl", cx_runs)
        counts["counterexample"] = len(cx_runs)
        if cfg.counterexample.check_robustness:
            props = counterexample_properties(cfg.counterexample.clique_size, cfg.global_.f)
            (out / "counterexample_graph.json").write_text(json.dumps(props, indent=2), encoding="utf-8")
        timings["counterexample"] = time.time() - t0
        say(f"counterexample: {len(cx_runs)} runs in {timings['counterexample']:.1f}s")

    if enabled("trajectories"):
        t0 = time.time()
        trajs = _map("trajectory", cfg, trajectory_jobs(cfg), nworkers)
        _write_jsonl(out / "trajectories.jsonl", trajs)
        counts["trajectories"], timings["trajectories"] = len(trajs), time.time() - t0
        say(f"trajectories: {len(trajs)} runs in {timings['trajectories']:.1f}s")

    meta = {
        "rdc_version": __version__,
        "config_name": cfg.name,
        "config_source": cfg.source_path,
        "config": cfg.to_dict(),
        "families": selected,
        "counts": counts,
        "timings_seconds": timings,
        "total_seconds": time.time() - t_start,
        "workers": nworkers,
        "python": sys.version,
        "platform": platform.platform(),
        "processor": platform.processor(),
        "finished_utc": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    (out / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta
