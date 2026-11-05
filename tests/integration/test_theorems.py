"""Executable checks of the paper's theoretical claims on randomized instances.

* Theorem 1 (window-hull safety): zero hull violations and zero excursions for any
  attack and schedule when F-hat >= F and the adversaries are F-local.
* Theorem 2 (liveness): convergence on (2F+1)-robust graphs.
* Proposition 1: on G_F with tau >= 1, scheduled delays freeze D(k) at 10;
  with tau = 0 consensus is reached.
* Ablation (Sec. VII-E): F-hat < F can break safety.
"""

import itertools

import pytest

from rdc.graphs import place_instance, scaled_radius, two_cluster_graph
from rdc.simulate import SimulationConfig, simulate

SCHEDULES = ["random", "fixed", "adversarial"]
ATTACKS = ["constant", "oscillating", "polarize", "replay"]


@pytest.mark.parametrize("seed,tau", [(2, 1), (5, 3), (9, 4)])
def test_theorem1_safety_all_attacks_and_schedules(seed, tau):
    graph, adv, x0 = place_instance(20, 2, seed, scaled_radius(20))
    for schedule, attack in itertools.product(SCHEDULES, ATTACKS):
        for f_hat in (2, 3):  # Theorem 1 also holds for any F-hat >= F
            cfg = SimulationConfig(
                f=2, f_hat=f_hat, tau=tau, schedule=schedule, attack=attack, max_steps=400, seed=seed
            )
            res = simulate(graph.neighbors, adv, x0, cfg)
            assert res.viol == 0, (schedule, attack, f_hat)
            assert res.excursion == 0.0, (schedule, attack, f_hat)


def test_theorem2_liveness_on_robust_graph():
    graph, adv, x0 = place_instance(20, 2, 4, scaled_radius(20))
    for schedule in SCHEDULES:
        cfg = SimulationConfig(f=2, tau=2, schedule=schedule, attack="oscillating", max_steps=20000, seed=4)
        res = simulate(graph.neighbors, adv, x0, cfg)
        assert res.t_conv is not None and res.D_final < 1e-6


def test_underestimated_f_breaks_safety():
    graph, adv, x0 = place_instance(20, 2, 0, scaled_radius(20))
    cfg = SimulationConfig(f=2, f_hat=0, tau=2, schedule="random", attack="constant", max_steps=300, seed=0)
    res = simulate(graph.neighbors, adv, x0, cfg)
    assert res.viol > 0 and res.excursion > 0


@pytest.mark.parametrize("f,tau", [(1, 1), (2, 1), (2, 3), (3, 2)])
def test_proposition1_scheduled_delays_block_consensus(f, tau):
    a = 2 * f + 1
    graph, hubs = two_cluster_graph(a, f)
    x0 = [10.0] * a + [0.0] * a + [0.0] * f
    cfg = SimulationConfig(f=f, tau=tau, schedule="adversarial", attack="polarize", max_steps=300, seed=3)
    res = simulate(graph.neighbors, hubs, x0, cfg, record=True)
    assert res.t_conv is None
    assert all(d == pytest.approx(10.0) for d in res.D)
    assert res.viol == 0


@pytest.mark.parametrize("f", [1, 2, 3])
def test_proposition1_no_delay_reaches_consensus(f):
    a = 2 * f + 1
    graph, hubs = two_cluster_graph(a, f)
    x0 = [10.0] * a + [0.0] * a + [0.0] * f
    cfg = SimulationConfig(f=f, tau=0, schedule="adversarial", attack="polarize", max_steps=5000, seed=3)
    assert simulate(graph.neighbors, hubs, x0, cfg).t_conv is not None


def test_simulation_input_validation():
    graph, hubs = two_cluster_graph(5, 2)
    cfg = SimulationConfig(f=2, tau=1, schedule="fixed", attack="constant", max_steps=10)
    with pytest.raises(ValueError):
        simulate(graph.neighbors, hubs, [0.0] * 3, cfg)
    with pytest.raises(ValueError):
        simulate(graph.neighbors, [99], [0.0] * graph.n, cfg)
    with pytest.raises(ValueError):
        SimulationConfig(f=2, tau=1, schedule="teleport", attack="constant")
