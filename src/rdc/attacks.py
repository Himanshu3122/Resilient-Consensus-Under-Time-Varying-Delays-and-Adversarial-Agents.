"""Adversary models of the paper (Sec. IV-B, VI-B).

* ``constant``: malicious, broadcasts ``adv_hi`` (20) every step.
* ``oscillating``: malicious, broadcasts ``adv_hi`` at even steps and ``adv_lo`` (-10) at odd steps.
* ``polarize``: malicious, broadcasts the current normal maximum at even steps
  and the current normal minimum at odd steps.
* ``replay``: Byzantine stale replay. Every normal receiver at or above the
  current normal median gets the largest *initial* normal value ``M(0)``;
  every receiver below it gets the smallest ``m(0)``. These values bypass the
  delay channel, as in the paper's implementation.

Malicious broadcasts are written into the state history and therefore pass
through the same delay channel as normal values.
"""

from __future__ import annotations

from enum import StrEnum


class Attack(StrEnum):
    CONSTANT = "constant"
    OSCILLATING = "oscillating"
    POLARIZE = "polarize"
    REPLAY = "replay"

    @property
    def is_byzantine(self) -> bool:
        """Byzantine attacks send receiver-specific values outside the channel."""
        return self is Attack.REPLAY


def malicious_broadcast(
    attack: Attack,
    k: int,
    normal_max: float,
    normal_min: float,
    adv_hi: float,
    adv_lo: float,
) -> float | None:
    """Value a malicious adversary broadcasts at step ``k``; ``None`` for Byzantine attacks."""
    if attack is Attack.CONSTANT:
        return adv_hi
    if attack is Attack.OSCILLATING:
        return adv_hi if k % 2 == 0 else adv_lo
    if attack is Attack.POLARIZE:
        return normal_max if k % 2 == 0 else normal_min
    return None


def replay_value(receiver_upper: bool, initial_max: float, initial_min: float) -> float:
    """Stale-replay value sent to one receiver."""
    return initial_max if receiver_upper else initial_min
