"""Unit tests for the graph generators."""

import pytest

from rdc.graphs import growth_rgg, place_instance, scaled_radius, two_cluster_graph


def test_growth_rgg_seed_clique_and_min_degree():
    r = 5
    g = growth_rgg(20, r, seed=0)
    assert g.n == 20
    for i in range(2 * r - 1):  # seed clique
        assert set(range(2 * r - 1)) - {i} <= set(g.neighbors[i])
    assert g.min_degree >= r


def test_growth_rgg_is_deterministic():
    assert growth_rgg(30, 3, seed=4).neighbors == growth_rgg(30, 3, seed=4).neighbors


def test_growth_rgg_undirected_and_simple():
    g = growth_rgg(25, 3, seed=1)
    for i, nb in enumerate(g.neighbors):
        assert i not in nb
        assert len(nb) == len(set(nb))
        for j in nb:
            assert i in g.neighbors[j]


def test_growth_rgg_rejects_too_few_nodes():
    with pytest.raises(ValueError):
        growth_rgg(4, 3, seed=0)  # seed clique needs 2r-1 = 5 nodes


def test_paper_graph_statistics_seed0():
    # Reported in the paper's run log: seed 0 has 91 edges, min degree 5, max degree 13.
    g, adv, x0 = place_instance(20, 2, 0, scaled_radius(20))
    assert (g.num_edges, g.min_degree, g.max_degree) == (91, 5, 13)
    assert len(adv) == 2 and len(set(adv)) == 2
    assert all(0 <= v <= 10 for v in x0)


@pytest.mark.parametrize("f", [1, 2, 3])
def test_counterexample_structure(f):
    a = 2 * f + 1
    g, hubs = two_cluster_graph(a, f)
    assert g.n == 2 * a + f
    assert hubs == list(range(2 * a, 2 * a + f))
    # every normal node: a-1 clique neighbors, F cross neighbors, F hubs
    for v in range(2 * a):
        assert len(g.neighbors[v]) == (a - 1) + f + f
        assert sum(1 for u in g.neighbors[v] if u in hubs) == f
    expected_edges = 2 * a * (a - 1) // 2 + a * f + 2 * a * f + f * (f - 1) // 2
    assert g.num_edges == expected_edges


def test_counterexample_g2_matches_paper_figure():
    g, _ = two_cluster_graph(5, 2)
    assert (g.n, g.num_edges) == (12, 51)  # Fig. 3 caption


def test_scaled_radius():
    assert scaled_radius(20) == pytest.approx(0.35)
    assert scaled_radius(80) == pytest.approx(0.175)
