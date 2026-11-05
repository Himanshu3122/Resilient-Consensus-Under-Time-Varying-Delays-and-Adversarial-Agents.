"""Unit tests for the delay channel, schedulers, and attack models."""

import random

import pytest

from rdc.attacks import Attack, malicious_broadcast, replay_value
from rdc.channel import DelayChannel, Schedule


def _channel(schedule, tau=2, seed=0):
    ch = DelayChannel([0.0, 0.0], tau, schedule, random.Random(seed))
    for k in range(1, tau + 1):
        ch.push([float(k), float(-k)])
    return ch  # history: step values 0, 1, ..., tau


def test_history_initialized_with_x0():
    ch = DelayChannel([3.0], 4, Schedule.FIXED, random.Random(0))
    assert len(ch.history) == 5 and all(h == [3.0] for h in ch.history)


def test_fixed_schedule_delivers_oldest_value():
    ch = _channel(Schedule.FIXED, tau=3)
    assert ch.deliver(0, receiver_upper=True) == 0.0


def test_random_schedule_stays_inside_window():
    ch = _channel(Schedule.RANDOM, tau=3, seed=5)
    seen = {ch.deliver(0, True) for _ in range(200)}
    assert seen <= {0.0, 1.0, 2.0, 3.0}
    assert len(seen) > 1


def test_adversarial_schedule_polarizes():
    ch = _channel(Schedule.ADVERSARIAL, tau=2)
    ch.prepare_step()
    assert ch.deliver(0, receiver_upper=True) == 2.0  # stale high
    assert ch.deliver(0, receiver_upper=False) == 0.0  # stale low
    assert ch.deliver(1, receiver_upper=True) == 0.0  # sender 1 decreases: max is the oldest


def test_tau_zero_always_current():
    ch = DelayChannel([1.0], 0, Schedule.RANDOM, random.Random(0))
    ch.push([7.0])
    assert ch.deliver(0, True) == 7.0


def test_negative_tau_rejected():
    with pytest.raises(ValueError):
        DelayChannel([0.0], -1, Schedule.FIXED, random.Random(0))


def test_malicious_broadcasts():
    assert malicious_broadcast(Attack.CONSTANT, 3, 9, 1, 20, -10) == 20
    assert [malicious_broadcast(Attack.OSCILLATING, k, 9, 1, 20, -10) for k in range(3)] == [20, -10, 20]
    assert [malicious_broadcast(Attack.POLARIZE, k, 9, 1, 20, -10) for k in range(2)] == [9, 1]
    assert malicious_broadcast(Attack.REPLAY, 0, 9, 1, 20, -10) is None


def test_replay_is_byzantine_only():
    assert Attack.REPLAY.is_byzantine
    assert not any(a.is_byzantine for a in (Attack.CONSTANT, Attack.OSCILLATING, Attack.POLARIZE))
    assert replay_value(True, 9.5, 0.2) == 9.5
    assert replay_value(False, 9.5, 0.2) == 0.2
