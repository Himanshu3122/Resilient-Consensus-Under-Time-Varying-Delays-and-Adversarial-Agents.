"""Bit-for-bit regression against the research code that produced the paper.

``tests/fixtures/reference_runs.json`` is a subset of the original
``sim/results.json``. Every listed run is re-executed with the ``rdc``
package and must reproduce the stored metrics exactly.
"""

import json
from pathlib import Path

import pytest

from rdc.graphs import place_instance, scaled_radius, two_cluster_graph
from rdc.robustness import graph_masks, is_r_robust, is_rs_robust
from rdc.simulate import SimulationConfig, simulate

FIXTURE = json.loads((Path(__file__).resolve().parents[1] / "fixtures" / "reference_runs.json").read_text())
FIELDS = ("t_conv", "viol", "rate", "excursion", "D_final", "steps")


def _id(rec):
    return "-".join(str(rec.get(k)) for k in ("kind", "seed", "tau", "delay", "attack", "Fhat", "a") if k in rec)


@pytest.mark.parametrize("rec", FIXTURE["instance_runs"], ids=_id)
def test_instance_run_matches_original(rec):
    graph, adv, x0 = place_instance(rec["n"], 2, rec["seed"], scaled_radius(rec["n"]))
    cfg = SimulationConfig(
        f=2,
        tau=rec["tau"],
        schedule=rec["delay"],
        attack=rec["attack"],
        f_hat=rec["Fhat"],
        max_steps=40000,
        seed=rec["seed"],
    )
    got = simulate(graph.neighbors, adv, x0, cfg).to_dict()
    assert {k: got[k] for k in FIELDS} == rec["expected"]


@pytest.mark.parametrize("rec", FIXTURE["counterexample_runs"], ids=_id)
def test_counterexample_run_matches_original(rec):
    graph, hubs = two_cluster_graph(rec["a"], 2)
    x0 = [10.0] * rec["a"] + [0.0] * rec["a"] + [0.0, 0.0]
    cfg = SimulationConfig(f=2, tau=rec["tau"], schedule=rec["delay"], attack=rec["attack"], max_steps=5000, seed=3)
    got = simulate(graph.neighbors, hubs, x0, cfg).to_dict()
    assert {k: got[k] for k in FIELDS} == rec["expected"]


@pytest.mark.slow
def test_certification_seed0_matches_original():
    expected = FIXTURE["certification_seed0"]
    graph, _, _ = place_instance(20, 2, 0, scaled_radius(20))
    adj = graph_masks(graph)
    assert is_r_robust(adj, 20, 5) is expected["r5"]
    assert is_r_robust(adj, 20, 6) is expected["r6"]
    assert (graph.min_degree, graph.max_degree, graph.num_edges) == (
        expected["dmin"],
        expected["dmax"],
        expected["nedges"],
    )


@pytest.mark.slow
def test_counterexample_graph_properties_match_original():
    expected = FIXTURE["counterexample_graph"]
    graph, _ = two_cluster_graph(5, 2)
    adj = graph_masks(graph)
    assert graph.n == expected["n"] and graph.num_edges == expected["nedges"]
    assert is_rs_robust(adj, graph.n, 3, 3)[0] is expected["rs33"]
    assert is_r_robust(adj, graph.n, 4) is expected["r4"]
    assert is_r_robust(adj, graph.n, 5) is expected["r5"]
