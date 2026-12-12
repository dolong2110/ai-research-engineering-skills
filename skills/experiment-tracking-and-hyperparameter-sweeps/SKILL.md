---
name: experiment-tracking-and-hyperparameter-sweeps
description: >-
  Manage reproducible ML experiment registries, fair hyperparameter optimization
  (HPO) sweeps (Hydra/Optuna/W&B/MLflow/JSONL), multi-seed grid completeness,
  and power-law scaling-law fits. Enforces matched HPO trial budgets across
  proposed methods and baselines, logs failed/diverged runs, and outputs lossless
  summaries for experimental_log.md. Use when designing sweeps, auditing HPO
  fairness, or fitting neural scaling laws.
---

# Experiment Tracking, HPO Sweeps & Scaling Laws

One of the fastest ways to earn a rejection at NeurIPS/ICLR/ICML is **asymmetric hyperparameter tuning** (tuning the proposed method across 50 runs while leaving baselines at default hyperparameters) or dropping diverged seeds from tables.

## 1. Reproducible Sweep & Registry Discipline

1. **Immutable Run Manifests**:
   - Every run directory must persist: `config.yaml` (full resolved config), `git_commit` + dirty diff status, `seed`, hardware specs (GPU model, count, precision), wall-clock runtime, and structured `metrics.jsonl`.
2. **Matched HPO Budgets (Fair Baselines)**:
   - Give every compared method the **same search budget** (number of HPO trials or GPU-hours) and tune on the **validation split only**—never select checkpoints or hyperparameters using test metrics.
3. **Zero Silent Run Dropping**:
   - Record diverged/NaN/OOM runs explicitly in the sweep ledger with status (`ok`, `nan`, `oom`, `timeout`) and report crash rates alongside winning seed averages.
4. **Empirical Scaling-Law Hygiene**:
   - When claiming favorable scaling ($L(C) = A C^{-\alpha}$), fit across **$\ge 4$ orders/steps of scale** with optimal learning-rate / batch-size schedules per scale, report $R^2$ and residual error on held-out largest scales, and never extrapolate 100× from 2 noisy points.

## 2. Sweep Fairness & Scaling-Law Fit CLI

Run [audit_sweep_and_scaling.py](./scripts/audit_sweep_and_scaling.py) to audit sweep CSVs for HPO budget parity and missing seeds, or fit log-log power-law scaling curves:

```bash
# Audit HPO budget parity, missing seeds, NaN crash rate & top configs per method
python3 skills/experiment-tracking-and-hyperparameter-sweeps/scripts/audit_sweep_and_scaling.py sweep-audit \
  --input runs/sweep_ledger.csv --metric val_acc --direction max --min-seeds 3

# Fit power-law scaling y = A * x^(-alpha) and predict target compute/parameter scale
python3 skills/experiment-tracking-and-hyperparameter-sweeps/scripts/audit_sweep_and_scaling.py scaling-fit \
  --input runs/scaling_points.csv --x-col flops --y-col val_loss --predict-x 1e21

# Self-test the CLI
python3 skills/experiment-tracking-and-hyperparameter-sweeps/scripts/audit_sweep_and_scaling.py --self-test
```
