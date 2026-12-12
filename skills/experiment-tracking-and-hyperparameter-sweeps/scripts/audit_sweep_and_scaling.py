#!/usr/bin/env python3
"""Audit ML hyperparameter sweep fairness/completeness and fit power-law scaling curves."""

from __future__ import annotations

import argparse
import csv
import math
import pathlib
import sys
import tempfile
from collections import defaultdict
from typing import Dict, List, Sequence, Tuple


def _mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs)


def _std(xs: Sequence[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def audit_sweep(
    rows: Sequence[Dict[str, str]],
    metric_col: str,
    direction: str = "max",
    min_seeds: int = 3,
    budget_ratio_warn: float = 1.5,
) -> Dict[str, object]:
    """Audit sweep CSV rows for HPO trial-budget parity, failed runs, and best configs."""
    if not rows:
        raise ValueError("Sweep CSV is empty.")

    by_method_configs: Dict[str, set] = defaultdict(set)
    by_method_runs: Dict[str, int] = defaultdict(int)
    by_method_failed: Dict[str, int] = defaultdict(int)
    by_method_cfg_vals: Dict[Tuple[str, str], List[float]] = defaultdict(list)

    for row in rows:
        method = row["method"].strip()
        cfg = row["config_id"].strip()
        status = row.get("status", "ok").strip().lower()
        by_method_configs[method].add(cfg)
        by_method_runs[method] += 1

        raw_val = row.get(metric_col, "").strip()
        val = float("nan")
        if raw_val:
            try:
                val = float(raw_val)
            except ValueError:
                val = float("nan")

        if status != "ok" or not math.isfinite(val):
            by_method_failed[method] += 1
            continue
        by_method_cfg_vals[(method, cfg)].append(val)

    methods = sorted(by_method_runs.keys())
    trial_counts = {m: len(by_method_configs[m]) for m in methods}
    min_trials = min(trial_counts.values())
    max_trials = max(trial_counts.values())
    hpo_imbalance_ratio = (max_trials / min_trials) if min_trials > 0 else float("inf")

    best_per_method: Dict[str, Dict[str, object]] = {}
    under_seeded: List[Tuple[str, str, int]] = []
    for m in methods:
        candidates: List[Tuple[float, str, List[float]]] = []
        for (mm, cfg), vals in by_method_cfg_vals.items():
            if mm != m:
                continue
            if len(vals) < min_seeds:
                under_seeded.append((m, cfg, len(vals)))
            candidates.append((_mean(vals), cfg, vals))
        if not candidates:
            best_per_method[m] = {"config_id": "NONE", "mean": float("nan"), "std": float("nan"), "n_seeds": 0}
            continue
        candidates.sort(key=lambda t: t[0], reverse=(direction == "max"))
        b_mean, b_cfg, b_vals = candidates[0]
        best_per_method[m] = {
            "config_id": b_cfg,
            "mean": b_mean,
            "std": _std(b_vals),
            "n_seeds": len(b_vals),
        }

    return {
        "methods": methods,
        "trial_counts": trial_counts,
        "run_counts": dict(by_method_runs),
        "failed_counts": {m: by_method_failed[m] for m in methods},
        "hpo_imbalance_ratio": hpo_imbalance_ratio,
        "hpo_imbalance_warn": hpo_imbalance_ratio > budget_ratio_warn,
        "best_per_method": best_per_method,
        "under_seeded": under_seeded,
    }


def fit_power_law(xs: Sequence[float], ys: Sequence[float]) -> Dict[str, float]:
    """Fit y = A * x^(-alpha) via OLS in log-log space."""
    if len(xs) < 2 or len(xs) != len(ys):
        raise ValueError("Need at least 2 paired (x, y) observations.")
    if any(x <= 0 or y <= 0 for x, y in zip(xs, ys)):
        raise ValueError("Power-law log-log fit requires strictly positive x and y.")

    lx = [math.log(x) for x in xs]
    ly = [math.log(y) for y in ys]
    mx = _mean(lx)
    my = _mean(ly)
    sxx = sum((a - mx) ** 2 for a in lx)
    if sxx == 0.0:
        raise ValueError("All x values are identical; cannot fit slope.")
    slope = sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sxx
    intercept = my - slope * mx
    alpha = -slope
    coeff_a = math.exp(intercept)

    preds = [intercept + slope * a for a in lx]
    ss_res = sum((b - p) ** 2 for b, p in zip(ly, preds))
    ss_tot = sum((b - my) ** 2 for b in ly)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 1.0
    return {"A": coeff_a, "alpha": alpha, "r2": r2}


def cmd_sweep_audit(args: argparse.Namespace) -> int:
    with pathlib.Path(args.input).open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    rep = audit_sweep(rows, args.metric, args.direction, args.min_seeds, args.budget_ratio_warn)

    print(f"=== Hyperparameter Sweep Fairness & Registry Audit ({len(rows)} total runs) ===")
    print("| Method | HPO Configs | Total Runs | Failed/NaN | Best Config | Best Mean ± Std (Seeds) |")
    print("| :--- | :---: | :---: | :---: | :--- | :---: |")
    for m in rep["methods"]:
        b = rep["best_per_method"][m]
        best_str = f"{b['mean']:.4f} ± {b['std']:.4f} (n={b['n_seeds']})" if b["n_seeds"] > 0 else "N/A"
        print(
            f"| {m} | {rep['trial_counts'][m]} | {rep['run_counts'][m]} | {rep['failed_counts'][m]} | `{b['config_id']}` | {best_str} |"
        )
    if rep["hpo_imbalance_warn"]:
        print(
            f"[WARN] HPO trial budget imbalance ratio = {rep['hpo_imbalance_ratio']:.2f}x (> {args.budget_ratio_warn:.2f}x) — match HPO budgets across baselines!"
        )
    if rep["under_seeded"]:
        print(
            f"[WARN] {len(rep['under_seeded'])} (method, config_id) cell(s) have fewer than {args.min_seeds} valid seeds."
        )
    return 0


def cmd_scaling_fit(args: argparse.Namespace) -> int:
    with pathlib.Path(args.input).open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    xs = [float(r[args.x_col]) for r in rows]
    ys = [float(r[args.y_col]) for r in rows]
    fit = fit_power_law(xs, ys)
    print(f"=== Power-Law Scaling Fit ({len(xs)} scale points) ===")
    print(f"Fitted Law : {args.y_col} = {fit['A']:.4g} * ({args.x_col})^(-{fit['alpha']:.4f})")
    print(f"Log-Log R² : {fit['r2']:.5f}")
    if len(xs) < 4:
        print("[WARN] Fewer than 4 scale points — scaling exponent estimate has wide uncertainty.")
    if args.predict_x is not None:
        pred = fit["A"] * (args.predict_x ** (-fit["alpha"]))
        print(f"Extrapolated {args.y_col} at {args.x_col}={args.predict_x:.4g} : {pred:.6f}")
    return 0


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        ledger = pathlib.Path(tmp) / "sweep.csv"
        ledger.write_text(
            "method,config_id,seed,val_acc,status\n"
            "baseline,c1,0,0.80,ok\n"
            "baseline,c1,1,0.81,ok\n"
            "baseline,c1,2,0.82,ok\n"
            "ours,c1,0,0.83,ok\n"
            "ours,c1,1,0.84,ok\n"
            "ours,c1,2,0.85,ok\n"
            "ours,c2,0,0.86,ok\n"
            "ours,c2,1,nan,nan\n"
            "ours,c3,0,0.82,ok\n",
            encoding="utf-8",
        )
        with ledger.open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        rep = audit_sweep(rows, "val_acc", "max", min_seeds=3)
        assert rep["hpo_imbalance_warn"] is True
        assert rep["failed_counts"]["ours"] == 1
        assert len(rep["under_seeded"]) == 2

    xs = [1e3, 1e4, 1e5, 1e6]
    ys = [10.0 * (x ** -0.25) for x in xs]
    fit = fit_power_law(xs, ys)
    assert abs(fit["alpha"] - 0.25) < 1e-6
    assert abs(fit["A"] - 10.0) < 1e-6
    assert fit["r2"] > 0.999999

    print("[OK] audit_sweep_and_scaling.py self-test passed (HPO imbalance audit + power-law scaling fit).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit ML HPO sweeps and fit power-law scaling laws.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in deterministic verification tests.")
    sub = parser.add_subparsers(dest="cmd")

    p_sw = sub.add_parser("sweep-audit", help="Audit HPO trial parity, crash rates, and seed coverage.")
    p_sw.add_argument("--input", required=True, help="CSV with method, config_id, seed, <metric>, optional status.")
    p_sw.add_argument("--metric", required=True, help="Metric column name.")
    p_sw.add_argument("--direction", choices=["max", "min"], default="max")
    p_sw.add_argument("--min-seeds", type=int, default=3)
    p_sw.add_argument("--budget-ratio-warn", type=float, default=1.5)
    p_sw.set_defaults(func=cmd_sweep_audit)

    p_sc = sub.add_parser("scaling-fit", help="Fit power-law scaling y = A * x^(-alpha) in log-log space.")
    p_sc.add_argument("--input", required=True, help="CSV with scale points.")
    p_sc.add_argument("--x-col", required=True, help="Scale column (e.g., params or flops).")
    p_sc.add_argument("--y-col", required=True, help="Loss/error column.")
    p_sc.add_argument("--predict-x", type=float, default=None, help="Optional target x for extrapolation.")
    p_sc.set_defaults(func=cmd_scaling_fit)

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if not hasattr(args, "func"):
        parser.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
