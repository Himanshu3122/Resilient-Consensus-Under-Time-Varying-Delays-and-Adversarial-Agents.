# Changelog

All notable changes are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `scripts/revision/`: analyses reported in the revised manuscript (graph-clustered bootstrap CIs, second graph set, strict-robustness check, split frequency, own-timing counterexample) with a README.
- `configs/second_graph_set.toml`: paper protocol on seeds 10-19.

### Fixed

- Figure and equation references to the paper in docs and docstrings (trajectories, rate, and counterexample are Figs. 5-7; hull and diameter Eqs. (3)-(4); time constant Eq. (7)).

### Changed

- README and mapping docs describe the revised Theorem 2 ((F+1)-strict robustness) and Proposition 1 (adversaries that schedule only their own messages).

## [1.0.0] - 2026-11-05

### Added

- `rdc` package: timestamp-free delayed W-MSR (Algorithm 1), delay channel with random, fixed, and polarizing (Algorithm 2) schedules, four attack models, run metrics.
- Exact `r`- and `(r,s)`-robustness checks; growth construction of `r`-robust geometric graphs; counterexample family `G_F`; robustness check after removing a given node set.
- Theorem 2 horizon and rate bound.
- TOML configuration with validation; `configs/paper.toml` (full protocol) and `configs/smoke.toml`.
- Parallel experiment runner writing JSON Lines results and run metadata.
- Analysis that recomputes every results table of the paper and compares it with the reported values.
- `rdc` CLI: `run`, `analyze`, `simulate`, `certify`, `bound`, `validate-config`.
- 162 tests, including bit-for-bit regression against the original research code.
- Documentation, CI workflow, Dockerfile.

### Ported from

- The research scripts `sim/consensus.py`, `sim/robust.py`, `sim/run_all.py`, `sim/analyze.py`, and `sim/fit.py` that produced the paper's results. Behavior is unchanged; seeded outputs are identical.
