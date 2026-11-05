"""Graph generators used in the paper.

* :func:`growth_rgg` builds the random geometric graphs of Sec. VI-A, which are
  ``r``-robust by construction.
* :func:`two_cluster_graph` builds the counterexample family G_F of Sec. V-E.

Both generators reproduce the exact edge-insertion order of the code that
produced the paper's results. Neighbor-list order determines the order in
which random delays are drawn, so changing it would change every random-delay
run.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field


@dataclass
class Graph:
    """Undirected graph stored as neighbor lists.

    Attributes:
        neighbors: ``neighbors[i]`` lists the neighbors of node ``i``. For an
            undirected graph in-neighbors and out-neighbors coincide.
        edges: set of ``(u, v)`` pairs as inserted by the generator.
        points: node coordinates for geometric graphs, empty otherwise.
    """

    neighbors: list[list[int]]
    edges: set[tuple[int, int]]
    points: list[tuple[float, float]] = field(default_factory=list)

    @property
    def n(self) -> int:
        return len(self.neighbors)

    @property
    def num_edges(self) -> int:
        return len(self.edges)

    def degrees(self) -> list[int]:
        return [len(v) for v in self.neighbors]

    @property
    def max_degree(self) -> int:
        return max(self.degrees(), default=0)

    @property
    def min_degree(self) -> int:
        return min(self.degrees(), default=0)


def _neighbors_from_edges(n: int, edges: set[tuple[int, int]]) -> list[list[int]]:
    nbrs: list[list[int]] = [[] for _ in range(n)]
    for a, b in edges:
        nbrs[a].append(b)
        nbrs[b].append(a)
    return nbrs


def scaled_radius(n: int, base_radius: float = 0.35, reference_n: int = 20) -> float:
    """Connection radius ``0.35 * sqrt(20 / N)`` used in the paper (Sec. VI-A)."""
    if n <= 0:
        raise ValueError("n must be positive")
    return base_radius * math.sqrt(reference_n / n)


def growth_rgg(n: int, r: int, seed: int, radius: float = 0.35) -> Graph:
    """Geometric graph grown so that it is ``r``-robust by construction.

    Points are drawn uniformly in the unit square and ordered by distance from
    the center. The first ``2r - 1`` points form a clique (``K_{2r-1}`` is
    ``r``-robust). Each later point links to all earlier points within
    ``radius`` and, if that gives fewer than ``r`` links, to its ``r`` nearest
    earlier points. Adding a node with at least ``r`` in-neighbors preserves
    ``r``-robustness (LeBlanc et al. 2013; Zhang et al. 2015).
    """
    if r < 1:
        raise ValueError("r must be at least 1")
    if n < 2 * r - 1:
        raise ValueError(f"n={n} is smaller than the seed clique size 2r-1={2 * r - 1}")
    rng = random.Random(seed)
    pts = [(rng.random(), rng.random()) for _ in range(n)]
    pts.sort(key=lambda p: (p[0] - 0.5) ** 2 + (p[1] - 0.5) ** 2)
    edges: set[tuple[int, int]] = set()
    k0 = 2 * r - 1
    for i in range(k0):
        for j in range(i):
            edges.add((j, i))
    for i in range(k0, n):
        dists = sorted((math.dist(pts[i], pts[j]), j) for j in range(i))
        nb = [j for dist, j in dists if dist <= radius]
        if len(nb) < r:
            nb = [j for _, j in dists[:r]]
        for j in nb:
            edges.add((j, i))
    return Graph(_neighbors_from_edges(n, edges), edges, pts)


def two_cluster_graph(a: int, f: int) -> tuple[Graph, list[int]]:
    """Counterexample family G_F (paper Sec. V-E, Fig. 3).

    Two cliques ``A = {0..a-1}`` and ``B = {a..2a-1}``; node ``A_i`` links to
    ``B_i, ..., B_{i+F-1}`` (mod ``a``); ``F`` adversarial hubs
    ``2a..2a+F-1`` link to all normal nodes and to each other. The paper uses
    ``a = 2F + 1``.

    Returns:
        The graph and the list of hub (adversarial) node ids.
    """
    if a < 1 or f < 1:
        raise ValueError("a and f must be positive")
    if f > a:
        raise ValueError("f cannot exceed the clique size a")
    n = 2 * a + f
    edges: set[tuple[int, int]] = set()
    for c in (0, a):
        for i in range(a):
            for j in range(i):
                edges.add((c + j, c + i))
    for i in range(a):
        for t in range(f):
            edges.add((i, a + (i + t) % a))
    hubs = list(range(2 * a, n))
    for h in hubs:
        for v in range(2 * a):
            edges.add((v, h))
    for i in range(len(hubs)):
        for j in range(i):
            edges.add((hubs[j], hubs[i]))
    nbrs: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        nbrs[u].append(v)
        nbrs[v].append(u)
    return Graph(nbrs, edges), hubs


def place_instance(n: int, f: int, seed: int, radius: float) -> tuple[Graph, list[int], list[float]]:
    """Graph, adversary set, and initial states for one experiment instance.

    Matches the paper's protocol (Sec. VI-B): a ``(2F+1)``-robust geometric
    graph from ``seed``; ``F`` adversaries sampled uniformly and initial states
    drawn from ``U[0, 10]`` using a second generator seeded with ``1000 + seed``.
    """
    graph = growth_rgg(n, 2 * f + 1, seed, radius)
    rng = random.Random(1000 + seed)
    adversaries = rng.sample(range(n), f)
    x0 = [rng.uniform(0, 10) for _ in range(n)]
    return graph, adversaries, x0
