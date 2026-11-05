"""Unit tests for exact robustness checks."""

import itertools

import pytest

from rdc.graphs import two_cluster_graph
from rdc.robustness import (
    graph_masks,
    induced_masks,
    is_r_robust,
    is_r_robust_after_removal,
    is_rs_robust,
    reach_tables,
    to_masks,
)


def complete(n):
    return to_masks(n, itertools.combinations(range(n), 2))


@pytest.mark.parametrize("r", [2, 3, 4])  # r = 1 gives K_1, which is vacuously robust for every r
def test_complete_graph_k_2r_minus_1_is_r_robust(r):
    n = 2 * r - 1
    adj = complete(n)
    assert is_r_robust(adj, n, r)
    assert not is_r_robust(adj, n, r + 1)


def test_path_graph_is_1_but_not_2_robust():
    adj = to_masks(4, [(0, 1), (1, 2), (2, 3)])
    assert is_r_robust(adj, 4, 1)
    assert not is_r_robust(adj, 4, 2)


def test_disconnected_graph_not_1_robust():
    adj = to_masks(4, [(0, 1), (2, 3)])
    assert not is_r_robust(adj, 4, 1)


def test_rs_robust_returns_witness():
    adj = to_masks(4, [(0, 1), (1, 2), (2, 3)])
    ok, witness = is_rs_robust(adj, 4, 2, 2)
    assert not ok
    s1, s2 = witness
    assert s1 and s2 and not (s1 & s2)


def test_reach_table_counts():
    adj = to_masks(3, [(0, 1), (1, 2)])
    xcount, card = reach_tables(adj, 3, 1)
    assert card[0b111] == 3
    assert xcount[0b001] == 1  # node 0 has neighbor 1 outside {0}
    assert xcount[0b111] == 0


def test_induced_masks_relabel():
    adj = complete(4)
    sub = induced_masks(adj, [0, 2, 3])
    assert sub == complete(3)


def test_counterexample_g1_properties():
    """Proposition 1 for F = 1 (7 nodes): (2,2)-robust and 2-robust, not 3-robust, not 2-strictly robust."""
    g, hubs = two_cluster_graph(3, 1)
    adj = graph_masks(g)
    assert is_rs_robust(adj, g.n, 2, 2)[0]
    assert is_r_robust(adj, g.n, 2)
    assert not is_r_robust(adj, g.n, 3)
    assert not is_r_robust_after_removal(adj, g.n, hubs, 2)


def test_size_limit_enforced():
    with pytest.raises(ValueError):
        reach_tables([0] * 30, 30, 1)
