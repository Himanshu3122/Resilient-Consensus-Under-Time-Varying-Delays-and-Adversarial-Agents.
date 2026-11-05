"""One simulation run of timestamp-free delayed W-MSR (paper Sec. III-VI).

The loop follows the code that produced the paper's results step by step, so
that seeded runs give identical outputs (checked by the regression tests).
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field

from rdc.attacks import Attack, malicious_broadcast, replay_value
from rdc.channel import DelayChannel, Schedule
from rdc.dynamics import trim_update
from rdc.metrics import fit_rate, window_hull

VIOLATION_TOL = 1e-12
CONVERGENCE_EPS = 1e-3


@dataclass(frozen=True)
class SimulationConfig:
    """Parameters of one run.

    Attributes:
        f: number of adversaries the trimming is designed for (the paper's F).
        tau: delay bound.
        schedule: delay schedule.
        attack: adversary model.
        f_hat: trimming parameter actually used by normal agents (defaults to ``f``).
        max_steps: step budget (paper: 40,000; 5,000 on the counterexample).
        tol: stop when the window diameter drops below this value (paper: 1e-6).
        seed: seed of the delay generator (random schedule only).
        adv_hi, adv_lo: values of the constant/oscillating attacks (paper: 20, -10).
        eps: threshold for the convergence time T_eps (paper: 1e-3).
    """

    f: int
    tau: int
    schedule: Schedule
    attack: Attack
    f_hat: int | None = None
    max_steps: int = 20000
    tol: float = 1e-6
    seed: int = 0
    adv_hi: float = 20.0
    adv_lo: float = -10.0
    eps: float = CONVERGENCE_EPS

    def __post_init__(self) -> None:
        object.__setattr__(self, "schedule", Schedule(self.schedule))
        object.__setattr__(self, "attack", Attack(self.attack))
        if self.f < 0 or self.tau < 0 or self.max_steps < 1:
            raise ValueError("f and tau must be non-negative and max_steps positive")
        if self.f_hat is not None and self.f_hat < 0:
            raise ValueError("f_hat must be non-negative")
        if not 0 < self.tol < self.eps:
            raise ValueError("require 0 < tol < eps")

    @property
    def trim_parameter(self) -> int:
        return self.f if self.f_hat is None else self.f_hat


@dataclass
class RunResult:
    """Outcome of one run (field names match the paper's ``results.json``).

    Attributes:
        t_conv: first step with ``D(k) < eps`` (``None`` if never reached).
        viol: number of steps with ``M(k+1) > M(k)`` or ``m(k+1) < m(k)``.
        rate: fitted per-step rate rho-hat (``None`` if too few tail points).
        excursion: largest distance of a normal state outside ``[m(0), M(0)]``.
        D_final: final window diameter.
        steps: number of steps executed.
        D: full diameter trace (only when ``record=True``).
    """

    t_conv: int | None
    viol: int
    rate: float | None
    excursion: float
    D_final: float
    steps: int
    D: list[float] | None = field(default=None, repr=False)

    def to_dict(self) -> dict[str, object]:
        d = asdict(self)
        if d["D"] is None:
            d.pop("D")
        return d


def simulate(
    neighbors: Sequence[Sequence[int]],
    adversaries: Sequence[int],
    x0: Sequence[float],
    config: SimulationConfig,
    record: bool = False,
) -> RunResult:
    """Run delayed W-MSR until ``D(k) < tol`` or ``max_steps``.

    Args:
        neighbors: in-neighbor lists (undirected graphs in all experiments).
        adversaries: adversarial node ids.
        x0: initial states for every node (adversary entries are used only as
            the pre-history of malicious broadcasts).
        config: run parameters.
        record: keep the full ``D(k)`` trace.
    """
    n = len(neighbors)
    if len(x0) != n:
        raise ValueError(f"x0 has {len(x0)} entries for {n} nodes")
    adv_set = set(adversaries)
    if any(a < 0 or a >= n for a in adv_set):
        raise ValueError("adversary id out of range")
    normal = [i for i in range(n) if i not in adv_set]
    if not normal:
        raise ValueError("at least one normal agent is required")

    f_hat = config.trim_parameter
    rng = random.Random(config.seed)
    channel = DelayChannel(x0, config.tau, config.schedule, rng)
    initial_max = max(x0[i] for i in normal)
    initial_min = min(x0[i] for i in normal)

    hull_max, hull_min = window_hull(channel.history, normal)
    diameters = [hull_max - hull_min]
    viol = 0
    excursion = 0.0
    t_conv: int | None = None

    for k in range(config.max_steps):
        cur = channel.current
        ordered = sorted(cur[i] for i in normal)
        median = ordered[len(ordered) // 2]  # upper median, as in the paper's code
        value = malicious_broadcast(config.attack, k, ordered[-1], ordered[0], config.adv_hi, config.adv_lo)
        if value is not None:
            for a in adversaries:
                cur[a] = value
        channel.prepare_step()

        new = list(cur)
        for i in normal:
            x_i = cur[i]
            upper = x_i >= median
            vals: list[float] = []
            for j in neighbors[i]:
                if j in adv_set and config.attack.is_byzantine:
                    vals.append(replay_value(upper, initial_max, initial_min))
                    continue
                vals.append(channel.deliver(j, upper))
            new[i] = trim_update(x_i, vals, f_hat)
            excursion = max(excursion, new[i] - initial_max, initial_min - new[i])
        channel.push(new)

        next_max, next_min = window_hull(channel.history, normal)
        if next_max > hull_max + VIOLATION_TOL or next_min < hull_min - VIOLATION_TOL:
            viol += 1
        hull_max, hull_min = next_max, next_min
        diameters.append(hull_max - hull_min)
        if t_conv is None and diameters[-1] < config.eps:
            t_conv = k + 1
        if diameters[-1] < config.tol:
            break

    return RunResult(
        t_conv=t_conv,
        viol=viol,
        rate=fit_rate(diameters, low=config.tol),
        excursion=excursion,
        D_final=diameters[-1],
        steps=len(diameters) - 1,
        D=diameters if record else None,
    )
