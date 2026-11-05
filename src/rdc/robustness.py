"""Exact graph-robustness checks by bitmask enumeration (paper Sec. V-B, VI-A).

Deciding robustness is coNP-complete (Zhang et al. 2015), so these checks are
exponential: ``O(2^N N)`` for ``r``-robustness and ``O(3^N)`` for
``(r, s)``-robustness. They are practical up to roughly ``N = 20-22`` in pure
Python. The paper certified its ``N = 20`` graphs this way (about 17 s each).

Definitions (LeBlanc et al. 2013). For ``S`` a subset of nodes,
``X_S^r = {i in S : |N_i minus S| >= r}``.

* ``r``-robust: for every pair of disjoint nonempty ``S1, S2``, at least one of
  ``X_{S1}^r``, ``X_{S2}^r`` is nonempty.
* ``(r, s)``-robust: for every such pair, ``X_{S1}^r = S1`` or
  ``X_{S2}^r = S2`` or ``|X_{S1}^r| + |X_{S2}^r| >= s``.
"""

from __future__ import annotations

from collections.abc import Iterable

from rdc.graphs import Graph

MAX_EXACT_NODES = 24


def to_masks(n: int, edges: Iterable[tuple[int, int]]) -> list[int]:
    """Undirected adjacency as bitmasks: bit ``j`` of ``adj[i]`` set iff ``{i, j}`` is an edge."""
    adj = [0] * n
    for i, j in edges:
        adj[i] |= 1 << j
        adj[j] |= 1 << i
    return adj


def graph_masks(graph: Graph) -> list[int]:
    return to_masks(graph.n, graph.edges)


def _check_size(n: int) -> None:
    if n > MAX_EXACT_NODES:
        raise ValueError(
            f"exact enumeration over 2^{n} subsets is infeasible; "
            f"limit is {MAX_EXACT_NODES} nodes (use a construction certificate or MILP)"
        )


def reach_tables(adj: list[int], n: int, r: int) -> tuple[list[int], list[int]]:
    """For every subset ``S`` (as a bitmask) return ``|X_S^r|`` and ``|S|``."""
    _check_size(n)
    size = 1 << n
    xcount = [0] * size
    card = [0] * size
    for s in range(1, size):
        low = s & -s
        rest = s ^ low
        card[s] = card[rest] + 1
        cnt = 0
        not_s = ~s
        t = s
        while t:
            b = t & -t
            j = b.bit_length() - 1
            if bin(adj[j] & not_s).count("1") >= r:
                cnt += 1
            t ^= b
        xcount[s] = cnt
    return xcount, card


def is_r_robust(adj: list[int], n: int, r: int) -> bool:
    """Exact ``r``-robustness test.

    A subset ``S`` is *bad* if ``X_S^r`` is empty. The graph is ``r``-robust
    iff no bad set has a bad nonempty subset in its complement. A
    sum-over-subsets OR pass computes "has a bad subset" for every mask.
    """
    if r <= 0:
        return True
    size = 1 << n
    full = size - 1
    xcount, _ = reach_tables(adj, n, r)
    bad = [False] * size
    for s in range(1, size):
        bad[s] = xcount[s] == 0
    has_bad_sub = bad[:]
    for b in range(n):
        bit = 1 << b
        for t in range(size):
            if t & bit and has_bad_sub[t ^ bit]:
                has_bad_sub[t] = True
    return not any(bad[s] and has_bad_sub[full ^ s] for s in range(1, size))


def is_rs_robust(adj: list[int], n: int, r: int, s: int) -> tuple[bool, tuple[int, int] | None]:
    """Exhaustive ``(r, s)``-robustness test over all ``3^n`` disjoint pairs.

    Returns:
        ``(True, None)`` if robust, otherwise ``(False, (S1, S2))`` with a
        violating pair of bitmasks.
    """
    size = 1 << n
    full = size - 1
    xcount, card = reach_tables(adj, n, r)
    for s1 in range(1, size):
        x1 = xcount[s1]
        if x1 == card[s1]:
            continue
        comp = full ^ s1
        s2 = comp
        while s2:
            x2 = xcount[s2]
            if x2 != card[s2] and x1 + x2 < s:
                return False, (s1, s2)
            s2 = (s2 - 1) & comp
    return True, None


def induced_masks(adj: list[int], keep: list[int]) -> list[int]:
    """Adjacency masks of the subgraph induced by ``keep`` (relabelled 0..len-1)."""
    index = {v: i for i, v in enumerate(keep)}
    out = [0] * len(keep)
    for v in keep:
        m = adj[v]
        for u in keep:
            if m >> u & 1:
                out[index[v]] |= 1 << index[u]
    return out


def is_r_robust_after_removal(adj: list[int], n: int, removed: Iterable[int], r: int) -> bool:
    """``r``-robustness of the graph after deleting the nodes in ``removed``.

    This is the building block of ``r``-strict robustness (Yuan and Ishii,
    Automatica 2025): a graph is ``r``-strictly robust if this holds for
    *every* ``F``-local set. This function checks one given set only. It
    is used to show that G_F fails strict robustness once its hubs are
    removed, not to certify strict robustness in general.
    """
    removed_set = set(removed)
    keep = [v for v in range(n) if v not in removed_set]
    return is_r_robust(induced_masks(adj, keep), len(keep), r)


def certify(graph: Graph, r: int) -> dict[str, object]:
    """Certificate used in the paper: ``r``-robust and not ``(r+1)``-robust, plus degree statistics."""
    adj = graph_masks(graph)
    return {
        f"r{r}": is_r_robust(adj, graph.n, r),
        f"r{r + 1}": is_r_robust(adj, graph.n, r + 1),
        "dmin": graph.min_degree,
        "dmax": graph.max_degree,
        "nedges": graph.num_edges,
    }
