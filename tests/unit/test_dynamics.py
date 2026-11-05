"""Unit tests for the W-MSR trimming rule (Algorithm 1)."""

import random

import pytest

from rdc.dynamics import trim, trim_update, uniform_alpha


def test_drops_f_largest_above_and_f_smallest_below():
    kept = trim(5.0, [1.0, 2.0, 3.0, 7.0, 8.0, 9.0], f_hat=2)
    assert sorted(kept) == [3.0, 7.0]


def test_drops_all_values_on_a_side_with_at_most_f():
    # Two values above, F = 2: both discarded (Algorithm 1, "otherwise all values above are discarded").
    assert trim(5.0, [6.0, 7.0, 1.0, 2.0, 3.0], f_hat=2) == [3.0]


def test_values_equal_to_own_state_are_always_kept():
    kept = trim(5.0, [5.0, 5.0, 9.0], f_hat=2)
    assert kept == [5.0, 5.0]


def test_f_hat_zero_is_plain_averaging():
    vals = [1.0, 4.0, 10.0]
    assert trim_update(2.0, vals, 0) == pytest.approx((2.0 + sum(vals)) / 4)


def test_update_uses_uniform_weights():
    # retained {3, 7}; (5 + 3 + 7) / 3
    assert trim_update(5.0, [1.0, 2.0, 3.0, 7.0, 8.0, 9.0], 2) == pytest.approx(5.0)


def test_update_is_convex_combination_of_own_state_and_retained_values():
    rng = random.Random(7)
    for _ in range(500):
        x = rng.uniform(-5, 5)
        vals = [rng.uniform(-20, 20) for _ in range(rng.randint(0, 12))]
        f = rng.randint(0, 3)
        kept = trim(x, vals, f)
        new = trim_update(x, vals, f)
        pool = [x, *kept]
        assert min(pool) - 1e-12 <= new <= max(pool) + 1e-12


def test_bracketing_lemma_with_f_adversarial_values():
    """Lemma 1: with at most F adversarial values, every retained value lies in the honest range."""
    rng = random.Random(11)
    for _ in range(2000):
        f = rng.randint(1, 3)
        honest = [rng.uniform(0, 10) for _ in range(rng.randint(2 * f + 1, 10))]
        adversarial = [rng.choice([-1e6, 1e6, rng.uniform(-50, 50)]) for _ in range(rng.randint(0, f))]
        x = rng.choice(honest)
        kept = trim(x, honest + adversarial, f)
        lo, hi = min([*honest, x]), max([*honest, x])
        assert all(lo <= y <= hi for y in kept)


def test_negative_f_hat_rejected():
    with pytest.raises(ValueError):
        trim(0.0, [1.0], -1)


def test_uniform_alpha():
    assert uniform_alpha(13) == pytest.approx(1 / 14)
    with pytest.raises(ValueError):
        uniform_alpha(-1)
