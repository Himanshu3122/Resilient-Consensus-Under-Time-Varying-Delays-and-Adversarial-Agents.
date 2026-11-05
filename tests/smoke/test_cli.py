"""Smoke tests: the command-line entry point runs real workflows in subprocesses."""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run_cli(*args, cwd=ROOT):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-m", "rdc", *args], cwd=cwd, env=env, capture_output=True, text=True, timeout=600, check=False
    )


def test_version():
    proc = run_cli("--version")
    assert proc.returncode == 0 and "rdc" in proc.stdout


def test_validate_config():
    proc = run_cli("validate-config", "--config", "configs/smoke.toml")
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["name"] == "smoke"


def test_simulate_single_run_and_trace(tmp_path):
    trace = tmp_path / "trace.csv"
    proc = run_cli(
        "simulate", "--tau", "2", "--schedule", "random", "--attack", "constant", "--seed", "0", "--trace", str(trace)
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["viol"] == 0 and out["t_conv"] is not None and out["edges"] == 91
    lines = trace.read_text().splitlines()
    assert lines[0] == "k,D" and len(lines) == out["steps"] + 2


def test_simulate_counterexample_freezes():
    proc = run_cli(
        "simulate",
        "--graph",
        "counterexample",
        "--tau",
        "1",
        "--schedule",
        "adversarial",
        "--attack",
        "polarize",
        "--max-steps",
        "200",
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["t_conv"] is None and out["D_final"] == 10.0


def test_bound():
    proc = run_cli("bound", "--taus", "0", "20")
    assert proc.returncode == 0
    assert "log10(1-rho_th)=-22.2" in proc.stdout


def test_smoke_config_run_and_analyze(tmp_path):
    out = tmp_path / "smoke"
    proc = run_cli("run", "--config", "configs/smoke.toml", "--out", str(out), "--workers", "2")
    assert proc.returncode == 0, proc.stderr
    meta = json.loads((out / "metadata.json").read_text())
    assert meta["counts"]["grid"] == 24
    proc = run_cli("analyze", "--results", str(out), "--reference", "reference/paper_reported.json")
    assert proc.returncode == 0, proc.stderr
    assert (out / "summary.md").is_file() and (out / "comparison_with_paper.md").is_file()


def test_bad_config_exits_with_error(tmp_path):
    bad = tmp_path / "bad.toml"
    bad.write_text('[grid]\nattacks = ["laser"]\n', encoding="utf-8")
    proc = run_cli("validate-config", "--config", str(bad))
    assert proc.returncode == 2
    assert "unknown values" in proc.stderr
