"""The timestamp-free delayed W-MSR update (paper Algorithm 1, Eq. (2)).

Agent ``i`` holds its own undelayed state ``x_i(k)`` and the latest value
received from every in-neighbor. Values strictly above ``x_i(k)`` and strictly
below it are trimmed separately: up to ``F`` of the largest values above and up
to ``F`` of the smallest values below are discarded. Values equal to
``x_i(k)`` are always kept. The retained values are averaged with ``x_i(k)``.
"""

from __future__ import annotations

from collections.abc import Sequence


def trim(x_i: float, values: Sequence[float], f_hat: int) -> list[float]:
    """Return the retained multiset R_i(k) of Algorithm 1 (lines 1-5).

    Args:
        x_i: the agent's own current state (the trimming reference).
        values: the latest value received from each in-neighbor.
        f_hat: trimming parameter used by the agent (the paper's F, or F-hat
            in the ablation).

    Returns:
        Retained values in the order ``kept_above + kept_below + equal``. The
        order matters only for floating-point summation and is kept identical
        to the code that produced the paper's results.
    """
    if f_hat < 0:
        raise ValueError(f"f_hat must be non-negative, got {f_hat}")
    above = sorted(v for v in values if v > x_i)
    below = sorted(v for v in values if v < x_i)
    equal = [v for v in values if v == x_i]
    kept_above = above[: max(0, len(above) - f_hat)]  # drop min(F,|U|) largest
    kept_below = below[min(f_hat, len(below)) :]  # drop min(F,|L|) smallest
    return kept_above + kept_below + equal


def trim_update(x_i: float, values: Sequence[float], f_hat: int) -> float:
    """One W-MSR step with uniform weights (Algorithm 1, lines 1-7).

    The weights are ``a_ii = a_iy = 1 / (1 + |R_i(k)|)``, which satisfy
    Assumption 1 with ``alpha = 1 / (1 + d_max)`` (paper Sec. VI-C).
    """
    kept = trim(x_i, values, f_hat)
    return (x_i + sum(kept)) / (1 + len(kept))


def uniform_alpha(max_degree: int) -> float:
    """Lower bound alpha on the uniform weights for a graph of maximum degree d_max."""
    if max_degree < 0:
        raise ValueError("max_degree must be non-negative")
    return 1.0 / (1.0 + max_degree)
