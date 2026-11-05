"""Unit tests for configuration loading and validation."""

from pathlib import Path

import pytest

from rdc.config import ConfigError, config_from_dict, load_config

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("name", ["paper.toml", "smoke.toml"])
def test_shipped_configs_load(name):
    cfg = load_config(ROOT / "configs" / name)
    assert cfg.global_.f == 2


def test_paper_config_matches_protocol():
    cfg = load_config(ROOT / "configs" / "paper.toml")
    assert cfg.grid.seeds == list(range(10))
    assert cfg.grid.taus == [0, 2, 5, 10, 20]
    assert len(cfg.grid.seeds) * len(cfg.grid.taus) * len(cfg.grid.schedules) * len(cfg.grid.attacks) == 600
    assert cfg.ablation.f_hats == [0, 1, 2, 3] and cfg.ablation.taus == [5]
    assert cfg.scalability.ns == [20, 40, 80, 160]
    assert cfg.counterexample.max_steps == 5000 and cfg.counterexample.delay_seed == 3
    assert cfg.global_.tol == 1e-6 and cfg.global_.eps == 1e-3


def test_missing_sections_are_disabled():
    cfg = config_from_dict({"meta": {"name": "x"}, "grid": {"seeds": [0], "taus": [0]}})
    assert cfg.grid.enabled and not cfg.ablation.enabled and not cfg.certification.enabled


@pytest.mark.parametrize(
    "raw",
    [
        {"grid": {"attacks": ["laser"]}},
        {"grid": {"schedules": ["instant"]}},
        {"grid": {"taus": [-1]}},
        {"grid": {"bogus": 1}},
        {"global": {"tol": 1e-2, "eps": 1e-3}},
        {"global": {"f": 2, "n": 5}},
        {"unknown_section": {}},
        {"meta": {"name": "../escape"}},
    ],
)
def test_invalid_configs_rejected(raw):
    with pytest.raises(ConfigError):
        config_from_dict(raw)


def test_missing_file(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "nope.toml")


def test_invalid_toml(tmp_path):
    p = tmp_path / "bad.toml"
    p.write_text("[grid\nseeds = [", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(p)


def test_workers_env_override(monkeypatch):
    cfg = config_from_dict({"global": {"workers": 3}})
    assert cfg.resolved_workers() == 3
    monkeypatch.setenv("RDC_WORKERS", "1")
    assert cfg.resolved_workers() == 1
    monkeypatch.setenv("RDC_WORKERS", "many")
    with pytest.raises(ConfigError):
        cfg.resolved_workers()
