"""Closed-form quantities from Theorem 2 (paper Sec. V-D, VII-C)."""

from __future__ import annotations

import math
from dataclasses import dataclass


def horizon(num_normal: int, tau: int) -> int:
    """Contraction horizon ``H = |N| (tau + 1) + tau``."""
    if num_normal < 1 or tau < 0:
        raise ValueError("num_normal must be >= 1 and tau >= 0")
    return num_normal * (tau + 1) + tau


@dataclass(frozen=True)
class RateBound:
    """Guaranteed contraction of Theorem 2.

    ``gamma = 1 - alpha^H / 2`` per horizon; the per-step rate is
    ``rho_th = gamma^(1/H)`` and ``1 - rho_th ~ alpha^H / (2H)``.
    Values far below double precision are reported through their base-10
    logarithm.
    """

    tau: int
    num_normal: int
    alpha: float
    horizon: int
    log10_one_minus_gamma: float
    log10_one_minus_rho: float


def rate_bound(num_normal: int, tau: int, max_degree: int) -> RateBound:
    """Theorem 2 bound for uniform weights (``alpha = 1/(1 + d_max)``)."""
    alpha = 1.0 / (1.0 + max_degree)
    h = horizon(num_normal, tau)
    log10_alpha_h = h * math.log10(alpha)
    return RateBound(
        tau=tau,
        num_normal=num_normal,
        alpha=alpha,
        horizon=h,
        log10_one_minus_gamma=log10_alpha_h - math.log10(2),
        log10_one_minus_rho=log10_alpha_h - math.log10(2) - math.log10(h),
    )
