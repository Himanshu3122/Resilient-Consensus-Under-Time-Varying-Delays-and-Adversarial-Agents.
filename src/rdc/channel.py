"""Bounded-delay channel and delay schedules (paper Eq. (1), Sec. VI-B, Algorithm 2).

The channel stores the global state vectors of the last ``tau + 1`` steps.
``history[-1]`` is step ``k`` and ``history[0]`` is step ``k - tau``. A
delivered value ``y_ij(k) = x_j(k - d_ij(k))`` with ``0 <= d_ij(k) <= tau``
is read from this buffer. States before time zero equal ``x(0)``.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from enum import StrEnum


class Schedule(StrEnum):
    RANDOM = "random"  # d_ij(k) ~ U{0, ..., tau}, independent per link and step
    FIXED = "fixed"  # d_ij(k) = tau (fixed maximal delay)
    ADVERSARIAL = "adversarial"  # polarizing scheduler, Algorithm 2


class DelayChannel:
    """Ring buffer of the last ``tau + 1`` global states plus the delivery rule."""

    def __init__(self, x0: Sequence[float], tau: int, schedule: Schedule, rng: random.Random) -> None:
        if tau < 0:
            raise ValueError("tau must be non-negative")
        self.tau = tau
        self.window = tau + 1
        self.schedule = schedule
        self.rng = rng
        self.history: list[list[float]] = [list(x0) for _ in range(self.window)]
        self._wmax: list[float] = []
        self._wmin: list[float] = []

    @property
    def current(self) -> list[float]:
        """State vector at step ``k`` (mutable: adversary broadcasts are written here)."""
        return self.history[-1]

    def prepare_step(self) -> None:
        """Cache per-sender window extrema needed by the adversarial scheduler."""
        if self.schedule is Schedule.ADVERSARIAL:
            n = len(self.history[0])
            self._wmax = [max(h[j] for h in self.history) for j in range(n)]
            self._wmin = [min(h[j] for h in self.history) for j in range(n)]

    def deliver(self, sender: int, receiver_upper: bool) -> float:
        """Value of ``sender`` delivered to a receiver at the current step.

        Args:
            sender: in-neighbor id ``j``.
            receiver_upper: whether the receiver's state is at or above the
                normal median (used only by the adversarial scheduler).
        """
        if self.schedule is Schedule.RANDOM:
            return self.history[self.window - 1 - self.rng.randint(0, self.tau)][sender]
        if self.schedule is Schedule.FIXED:
            return self.history[0][sender]
        # Algorithm 2: feed stale highs to the upper half, stale lows to the lower half.
        return self._wmax[sender] if receiver_upper else self._wmin[sender]

    def push(self, new_state: list[float]) -> None:
        """Advance one step: drop the oldest state and append ``x(k + 1)``."""
        self.history.pop(0)
        self.history.append(new_state)
