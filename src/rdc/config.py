"""Experiment configuration: TOML files validated into frozen dataclasses.

TOML is read with the standard-library ``tomllib`` (Python 3.11+), so the
package has no runtime dependencies. See ``configs/paper.toml`` for the full
protocol of the paper and ``configs/smoke.toml`` for a fast pipeline check.
"""

from __future__ import annotations

import os
import tomllib
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

from rdc.channel import Schedule


class ConfigError(ValueError):
    """Raised when a configuration file is missing, malformed, or inconsistent."""


ALL_SCHEDULES = [s.value for s in Schedule]
ALL_ATTACKS = ["constant", "oscillating", "replay", "polarize"]


def _check_choices(name: str, values: list[str], allowed: list[str]) -> None:
    bad = [v for v in values if v not in allowed]
    if bad:
        raise ConfigError(f"{name}: unknown values {bad}; allowed {allowed}")


def _check_nonneg(name: str, values: list[int]) -> None:
    if any((not isinstance(v, int)) or v < 0 for v in values):
        raise ConfigError(f"{name} must contain non-negative integers, got {values}")


@dataclass(frozen=True)
class GlobalConfig:
    f: int = 2
    n: int = 20
    base_radius: float = 0.35
    reference_n: int = 20
    tol: float = 1e-6
    eps: float = 1e-3
    adv_hi: float = 20.0
    adv_lo: float = -10.0
    workers: int = 0  # 0 = number of CPUs; overridden by RDC_WORKERS

    def validate(self) -> None:
        if self.f < 1:
            raise ConfigError("global.f must be >= 1")
        if self.n < 4 * self.f + 1:
            raise ConfigError("global.n must be at least 4F+1 (seed clique of the (2F+1)-robust graph)")
        if not 0 < self.tol < self.eps < 1:
            raise ConfigError("require 0 < global.tol < global.eps < 1")
        if self.workers < 0:
            raise ConfigError("global.workers must be >= 0")


@dataclass(frozen=True)
class SweepConfig:
    """A Cartesian sweep over seeds, delay bounds, schedules, and attacks."""

    enabled: bool = True
    seeds: list[int] = field(default_factory=list)
    taus: list[int] = field(default_factory=list)
    schedules: list[str] = field(default_factory=lambda: list(ALL_SCHEDULES))
    attacks: list[str] = field(default_factory=lambda: list(ALL_ATTACKS))
    max_steps: int = 40000

    def validate(self, name: str) -> None:
        _check_nonneg(f"{name}.seeds", self.seeds)
        _check_nonneg(f"{name}.taus", self.taus)
        _check_choices(f"{name}.schedules", self.schedules, ALL_SCHEDULES)
        _check_choices(f"{name}.attacks", self.attacks, ALL_ATTACKS)
        if self.max_steps < 1:
            raise ConfigError(f"{name}.max_steps must be positive")


@dataclass(frozen=True)
class AblationConfig(SweepConfig):
    f_hats: list[int] = field(default_factory=lambda: [0, 1, 2, 3])

    def validate(self, name: str) -> None:
        super().validate(name)
        _check_nonneg(f"{name}.f_hats", self.f_hats)


@dataclass(frozen=True)
class ScalabilityConfig(SweepConfig):
    ns: list[int] = field(default_factory=lambda: [20, 40, 80, 160])

    def validate(self, name: str) -> None:
        super().validate(name)
        _check_nonneg(f"{name}.ns", self.ns)


@dataclass(frozen=True)
class CounterexampleConfig(SweepConfig):
    clique_size: int = 5  # a = 2F + 1 in the paper
    delay_seed: int = 3
    initial_a: float = 10.0
    initial_b: float = 0.0
    check_robustness: bool = True

    def validate(self, name: str) -> None:
        super().validate(name)
        if self.clique_size < 1:
            raise ConfigError(f"{name}.clique_size must be positive")


@dataclass(frozen=True)
class TrajectoryConfig(SweepConfig):
    points: int = 120

    def validate(self, name: str) -> None:
        super().validate(name)
        if self.points < 1:
            raise ConfigError(f"{name}.points must be positive")


@dataclass(frozen=True)
class CertificationConfig:
    enabled: bool = True
    seeds: list[int] = field(default_factory=list)

    def validate(self, name: str) -> None:
        _check_nonneg(f"{name}.seeds", self.seeds)


@dataclass(frozen=True)
class ExperimentConfig:
    name: str
    description: str
    global_: GlobalConfig
    grid: SweepConfig
    ablation: AblationConfig
    scalability: ScalabilityConfig
    counterexample: CounterexampleConfig
    trajectories: TrajectoryConfig
    certification: CertificationConfig
    source_path: str = ""

    def validate(self) -> None:
        self.global_.validate()
        self.grid.validate("grid")
        self.ablation.validate("ablation")
        self.scalability.validate("scalability")
        self.counterexample.validate("counterexample")
        self.trajectories.validate("trajectories")
        self.certification.validate("certification")
        if self.counterexample.clique_size < self.global_.f:
            raise ConfigError("counterexample.clique_size must be >= global.f")

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["global"] = d.pop("global_")
        return d

    def resolved_workers(self) -> int:
        env = os.environ.get("RDC_WORKERS")
        if env:
            try:
                value = int(env)
            except ValueError as exc:
                raise ConfigError(f"RDC_WORKERS must be an integer, got {env!r}") from exc
            if value < 0:
                raise ConfigError("RDC_WORKERS must be >= 0")
            return value or (os.cpu_count() or 1)
        return self.global_.workers or (os.cpu_count() or 1)


def _build(cls: type, data: Mapping[str, Any], section: str) -> Any:
    known = {f.name for f in fields(cls)}
    unknown = set(data) - known
    if unknown:
        raise ConfigError(f"[{section}] has unknown keys {sorted(unknown)}")
    try:
        return cls(**data)
    except TypeError as exc:
        raise ConfigError(f"[{section}]: {exc}") from exc


def load_config(path: str | Path) -> ExperimentConfig:
    """Load and validate an experiment configuration from a TOML file."""
    p = Path(path)
    if not p.is_file():
        raise ConfigError(f"configuration file not found: {p}")
    try:
        raw = tomllib.loads(p.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"{p}: invalid TOML: {exc}") from exc
    return config_from_dict(raw, source_path=str(p))


def config_from_dict(raw: Mapping[str, Any], source_path: str = "") -> ExperimentConfig:
    allowed = {"meta", "global", "grid", "ablation", "scalability", "counterexample", "trajectories", "certification"}
    unknown = set(raw) - allowed
    if unknown:
        raise ConfigError(f"unknown sections {sorted(unknown)}")
    meta = raw.get("meta", {})
    disabled = {"enabled": False}
    cfg = ExperimentConfig(
        name=str(meta.get("name", "experiment")),
        description=str(meta.get("description", "")),
        global_=_build(GlobalConfig, raw.get("global", {}), "global"),
        grid=_build(SweepConfig, raw.get("grid", disabled), "grid"),
        ablation=_build(AblationConfig, raw.get("ablation", disabled), "ablation"),
        scalability=_build(ScalabilityConfig, raw.get("scalability", disabled), "scalability"),
        counterexample=_build(CounterexampleConfig, raw.get("counterexample", disabled), "counterexample"),
        trajectories=_build(TrajectoryConfig, raw.get("trajectories", disabled), "trajectories"),
        certification=_build(CertificationConfig, raw.get("certification", disabled), "certification"),
        source_path=source_path,
    )
    if not all(ch.isalnum() or ch in "-_." for ch in cfg.name):
        raise ConfigError("meta.name may contain only letters, digits, '-', '_' and '.'")
    cfg.validate()
    return cfg
