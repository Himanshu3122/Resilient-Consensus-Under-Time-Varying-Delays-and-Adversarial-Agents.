"""Integration test: configuration -> experiment runner -> result files -> analysis."""

import json
from pathlib import Path

from rdc.analysis import compare_with_paper, load_results, render_comparison, render_markdown, summarize
from rdc.config import config_from_dict
from rdc.experiments import run_experiments

ROOT = Path(__file__).resolve().parents[2]

TINY = {
    "meta": {"name": "tiny"},
    "global": {"workers": 1},
    "grid": {
        "seeds": [0],
        "taus": [0, 2],
        "schedules": ["random", "adversarial"],
        "attacks": ["constant", "replay"],
        "max_steps": 2000,
    },
    "ablation": {
        "seeds": [0],
        "taus": [2],
        "f_hats": [1, 2],
        "schedules": ["fixed"],
        "attacks": ["constant"],
        "max_steps": 200,
    },
    "scalability": {
        "seeds": [0],
        "ns": [20],
        "taus": [0],
        "schedules": ["adversarial"],
        "attacks": ["replay"],
        "max_steps": 2000,
    },
    "counterexample": {
        "taus": [0, 1],
        "schedules": ["adversarial"],
        "attacks": ["polarize", "oscillating", "replay"],
        "max_steps": 200,
        "check_robustness": False,
    },
    "trajectories": {
        "seeds": [0],
        "taus": [0],
        "schedules": ["random"],
        "attacks": ["constant"],
        "max_steps": 500,
        "points": 10,
    },
}


def test_pipeline_end_to_end(tmp_path):
    cfg = config_from_dict(TINY)
    meta = run_experiments(cfg, tmp_path, workers=1)
    assert meta["counts"] == {"grid": 8, "ablation": 2, "scalability": 1, "counterexample": 6, "trajectories": 1}
    for name in ("metadata.json", "runs.jsonl", "counterexample.jsonl", "trajectories.jsonl"):
        assert (tmp_path / name).is_file()

    results = load_results(tmp_path)
    assert len(results["runs"]) == 11
    summary = summarize(results)
    assert summary["safety"]["hull_violations"] == 0
    assert summary["safety"]["converged"] == 8
    assert summary["ablation"][2]["hull_violations"] == 0
    assert summary["counterexample"]["adversarial|polarize|1"]["t_conv"] is None
    assert summary["counterexample"]["adversarial|polarize|0"]["t_conv"] is not None
    traj = results["trajectories"][0]["traj"]
    assert traj[0][0] == 0 and traj[-1][1] < 1e-6

    report = render_markdown(summary)
    assert "Convergence time" in report and "Counterexample" in report

    reference = json.loads((ROOT / "reference" / "paper_reported.json").read_text(encoding="utf-8"))
    rows = compare_with_paper(summary, reference)
    by_item = {r["item"]: r for r in rows}
    # tau=0 adversarial on G_2 is reported as 28 steps for both malicious hubs
    assert by_item["Table V malicious adversarial|0"]["match"]
    assert by_item["Table V malicious adversarial|1"]["match"]
    assert "items match" in render_comparison(rows)


def test_multiprocessing_matches_serial(tmp_path):
    cfg = config_from_dict(
        {
            "meta": {"name": "mp"},
            "grid": {
                "seeds": [0, 1],
                "taus": [2],
                "schedules": ["random"],
                "attacks": ["oscillating"],
                "max_steps": 2000,
            },
        }
    )
    run_experiments(cfg, tmp_path / "serial", workers=1)
    run_experiments(cfg, tmp_path / "parallel", workers=2)

    def strip(path):
        return [{k: v for k, v in r.items() if k != "wall"} for r in load_results(path)["runs"]]

    assert strip(tmp_path / "serial") == strip(tmp_path / "parallel")
