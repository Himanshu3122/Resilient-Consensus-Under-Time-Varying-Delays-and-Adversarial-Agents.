"""Resilient delayed consensus (rdc).

Reference implementation of timestamp-free W-MSR consensus under bounded
time-varying delays and adversarial agents, with exact graph-robustness
certification and the experiment pipeline of the accompanying paper.

The package uses only the Python standard library.
"""

from rdc.dynamics import trim_update
from rdc.graphs import Graph, growth_rgg, two_cluster_graph
from rdc.simulate import RunResult, SimulationConfig, simulate

__all__ = [
    "Graph",
    "RunResult",
    "SimulationConfig",
    "growth_rgg",
    "simulate",
    "trim_update",
    "two_cluster_graph",
]

__version__ = "1.0.0"
