"""Unit tests for metrics and the Theorem 2 bound."""

import math

import pytest

from rdc.analysis import mean_std, ols
from rdc.metrics import fit_rate, time_constant, window_hull
from rdc.theory import horizon, rate_bound


def test_window_hull_over_history_and_normal_agents():
    history = [[1.0, 5.0, 100.0], [2.0, 4.0, -100.0]]
    assert window_hull(history, normal=[0, 1]) == (5.0, 1.0)


def test_fit_rate_recovers_geometric_decay():
    rho = 0.9
    trace = [10 * rho**k for k in range(400)]
    assert fit_rate(trace, low=1e-6) == pytest.approx(rho, rel=1e-9)


def test_fit_rate_none_with_too_few_points():
    assert fit_rate([1.0, 0.05, 0.01, 1e-7], low=1e-6) is None


def test_time_constant():
    assert time_constant(math.exp(-0.25)) == pytest.approx(4.0)
    with pytest.raises(ValueError):
        time_constant(1.0)


def test_horizon_formula():
    assert horizon(18, 0) == 18
    assert horizon(18, 20) == 18 * 21 + 20


def test_rate_bound_matches_paper_magnitudes():
    # Sec. VII-C: about 1e-22 at tau = 0 and 1e-459 at tau = 20 (|N| = 18, d_max = 13).
    assert round(rate_bound(18, 0, 13).log10_one_minus_rho) == -22
    assert round(rate_bound(18, 20, 13).log10_one_minus_rho) == -459


def test_ols_exact_line():
    fit = ols([0.0, 1.0, 2.0, 3.0], [1.0, 3.0, 5.0, 7.0])
    assert fit["slope"] == pytest.approx(2.0)
    assert fit["intercept"] == pytest.approx(1.0)
    assert fit["r2"] == pytest.approx(1.0)
    assert fit["se"] == pytest.approx(0.0, abs=1e-12)


def test_mean_std_handles_missing():
    assert mean_std([None, None]) is None
    assert mean_std([3, None]) == (3.0, 0.0)
    m, s = mean_std([1, 2, 3])
    assert (m, s) == (2, 1.0)
