"""Metrics of the paper (Sec. VI-C): window hull, diameter, rate fit, time constant."""

from __future__ import annotations

import math
from collections.abc import Sequence


def window_hull(history: Sequence[Sequence[float]], normal: Sequence[int]) -> tuple[float, float]:
    """``(M(k), m(k))`` of Eq. (3): extrema of normal states over the stored window.

    ``history`` holds the global state vectors for steps ``k - tau, ..., k``.
    """
    upper = max(h[i] for h in history for i in normal)
    lower = min(h[i] for h in history for i in normal)
    return upper, lower


def fit_rate(diameters: Sequence[float], low: float, high: float = 1e-1, min_points: int = 6) -> float | None:
    """Per-step contraction rate rho-hat (Sec. VI-C).

    Least-squares slope of ``log D(k)`` against ``k`` over the points with
    ``low < D(k) < high``, exponentiated. Returns ``None`` when fewer than
    ``min_points`` points fall in the window (the paper's code requires more
    than five).
    """
    pts = [(k, math.log(d)) for k, d in enumerate(diameters) if low < d < high]
    if len(pts) < min_points:
        return None
    mean_k = sum(p[0] for p in pts) / len(pts)
    mean_l = sum(p[1] for p in pts) / len(pts)
    num = sum((p[0] - mean_k) * (p[1] - mean_l) for p in pts)
    den = sum((p[0] - mean_k) ** 2 for p in pts)
    return math.exp(num / den)


def time_constant(rate: float) -> float:
    """``t_c = -1 / ln(rho)`` of Eq. (7)."""
    if not 0.0 < rate < 1.0:
        raise ValueError(f"rate must lie in (0, 1), got {rate}")
    return -1.0 / math.log(rate)
