#!/usr/bin/env python3
"""Evaluate learning-augmented consistency/robustness curves, learned Bloom filters, and CO optimality gaps."""

from __future__ import annotations

import argparse
import csv
import math
import pathlib
import sys
import tempfile
from typing import Dict, List, Sequence


def evaluate_consistency_robustness(rows: Sequence[Dict[str, str]]) -> Dict[str, float]:
    """Compute consistency (eta=0), robustness (max ratio), and classic baseline ratio from CSV."""
    if not rows:
        raise ValueError("Empty consistency/robustness CSV.")
    by_eta: List[tuple] = []
    for r in rows:
        eta = float(r["eta"])
        algo = float(r["algo_cost"])
        opt = float(r["opt_cost"])
        classic = float(r["classic_cost"])
        if opt <= 0:
            raise ValueError(f"opt_cost must be > 0, got {opt}")
        by_eta.append((eta, algo / opt, classic / opt))
    by_eta.sort(key=lambda t: t[0])

    min_eta = by_eta[0][0]
    consistency_ratios = [cr for eta, cr, _ in by_eta if abs(eta - min_eta) <= 1e-12]
    consistency = sum(consistency_ratios) / len(consistency_ratios)
    robustness = max(cr for _, cr, _ in by_eta)
    classic_worst = max(cl for _, _, cl in by_eta)
    avg_ratio = sum(cr for _, cr, _ in by_eta) / len(by_eta)
    return {
        "n": float(len(by_eta)),
        "min_eta": min_eta,
        "max_eta": by_eta[-1][0],
        "consistency_ratio": consistency,
        "robustness_ratio": robustness,
        "classic_worst_ratio": classic_worst,
        "mean_ratio": avg_ratio,
    }


def evaluate_learned_bloom_budget(
    n_keys: int,
    target_fpr: float,
    model_bytes: int,
    fn_rate: float,
    model_fpr: float,
) -> Dict[str, float]:
    """Compare total byte budget (model + backup Bloom filter) vs. standard Bloom filter."""
    if n_keys <= 0 or not (0.0 < target_fpr < 1.0):
        raise ValueError("n_keys must be > 0 and 0 < target_fpr < 1.")
    if not (0.0 <= fn_rate <= 1.0) or not (0.0 <= model_fpr < 1.0):
        raise ValueError("fn_rate and model_fpr must be valid probabilities.")

    bits_per_key_factor = 1.0 / (math.log(2.0) ** 2)
    classic_bits = n_keys * bits_per_key_factor * (-math.log(target_fpr))
    classic_bytes = classic_bits / 8.0

    # Overall FPR <= model_fpr + (1 - model_fpr) * backup_fpr
    if model_fpr >= target_fpr:
        backup_fpr = 0.0
        backup_bytes = float("inf")
    else:
        backup_fpr = max(1e-12, (target_fpr - model_fpr) / max(1e-12, 1.0 - model_fpr))
        backup_keys = n_keys * fn_rate
        backup_bytes = (backup_keys * bits_per_key_factor * (-math.log(backup_fpr))) / 8.0

    learned_total_bytes = model_bytes + backup_bytes
    compression_ratio = classic_bytes / learned_total_bytes if learned_total_bytes > 0 else 0.0
    return {
        "classic_bytes": classic_bytes,
        "model_bytes": float(model_bytes),
        "backup_bytes": backup_bytes,
        "learned_total_bytes": learned_total_bytes,
        "backup_fpr": backup_fpr,
        "compression_ratio": compression_ratio,
    }


def evaluate_co_optimality_gap(
    rows: Sequence[Dict[str, str]],
    sense: str = "min",
) -> Dict[str, float]:
    """Compute mean/max Optimality Gap (%) and feasibility rate against Best Known Solution (BKS)."""
    if not rows:
        raise ValueError("Empty combinatorial optimization CSV.")
    gaps: List[float] = []
    infeasible = 0
    for r in rows:
        feasible = str(r.get("feasible", "true")).strip().lower() in {"1", "true", "yes"}
        if not feasible:
            infeasible += 1
            continue
        obj = float(r["method_obj"])
        bks = float(r["bks_obj"])
        denom = abs(bks) if abs(bks) > 1e-12 else 1.0
        gap = ((obj - bks) / denom * 100.0) if sense == "min" else ((bks - obj) / denom * 100.0)
        gaps.append(gap)

    n = len(rows)
    return {
        "n": float(n),
        "feasible_rate": (n - infeasible) / n,
        "infeasible_count": float(infeasible),
        "mean_gap_pct": (sum(gaps) / len(gaps)) if gaps else float("nan"),
        "max_gap_pct": max(gaps) if gaps else float("nan"),
    }


def cmd_predictions(args: argparse.Namespace) -> int:
    with pathlib.Path(args.input).open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    res = evaluate_consistency_robustness(rows)
    print(f"=== Learning-Augmented Algorithm Consistency / Robustness ({int(res['n'])} points) ===")
    print(f"Consistency (eta={res['min_eta']:.3g}) : {res['consistency_ratio']:.4f}x OPT")
    print(f"Robustness  (worst-case) : {res['robustness_ratio']:.4f}x OPT (classic worst = {res['classic_worst_ratio']:.4f}x OPT)")
    print(f"Mean Competitive Ratio   : {res['mean_ratio']:.4f}x OPT across eta in [{res['min_eta']:.3g}, {res['max_eta']:.3g}]")
    return 0


def cmd_bloom(args: argparse.Namespace) -> int:
    res = evaluate_learned_bloom_budget(args.n_keys, args.target_fpr, args.model_bytes, args.fn_rate, args.model_fpr)
    print("=== Learned Bloom Filter Total Memory Audit ===")
    print(f"Classical Bloom Filter : {res['classic_bytes'] / 1024:.2f} KB (target FPR={args.target_fpr:.4g})")
    print(
        f"Learned + Backup Total : {res['learned_total_bytes'] / 1024:.2f} KB "
        f"(model={res['model_bytes'] / 1024:.2f} KB + backup={res['backup_bytes'] / 1024:.2f} KB)"
    )
    print(f"Memory Savings Ratio   : {res['compression_ratio']:.2f}x")
    if res["compression_ratio"] < 1.0:
        print("[WARN] Learned Bloom filter (including model + backup bytes) uses MORE memory than a classical Bloom filter!")
    return 0


def cmd_co_gap(args: argparse.Namespace) -> int:
    with pathlib.Path(args.input).open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    res = evaluate_co_optimality_gap(rows, args.sense)
    print(f"=== Combinatorial Optimization Optimality Gap Audit ({int(res['n'])} instances, {args.sense}) ===")
    print(f"Feasibility Rate : {res['feasible_rate'] * 100:.2f}% (infeasible={int(res['infeasible_count'])})")
    print(f"Mean Gap vs BKS  : {res['mean_gap_pct']:+.3f}% | Worst Gap: {res['max_gap_pct']:+.3f}%")
    if res["infeasible_count"] > 0:
        print("[WARN] Infeasible solutions detected — never exclude infeasible instances from reported averages!")
    return 0


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        pred_csv = pathlib.Path(tmp) / "pred.csv"
        pred_csv.write_text(
            "eta,algo_cost,opt_cost,classic_cost\n"
            "0.0,1.05,1.0,1.58\n"
            "0.2,1.18,1.0,1.58\n"
            "1.0,1.45,1.0,1.58\n"
            "5.0,1.90,1.0,1.58\n",
            encoding="utf-8",
        )
        with pred_csv.open("r", encoding="utf-8") as f:
            pr = evaluate_consistency_robustness(list(csv.DictReader(f)))
        assert abs(pr["consistency_ratio"] - 1.05) < 1e-9
        assert abs(pr["robustness_ratio"] - 1.90) < 1e-9

        bl = evaluate_learned_bloom_budget(
            n_keys=1_000_000, target_fpr=0.01, model_bytes=200_000, fn_rate=0.10, model_fpr=0.004
        )
        assert bl["compression_ratio"] > 2.5

        co_csv = pathlib.Path(tmp) / "co.csv"
        co_csv.write_text(
            "instance,method_obj,bks_obj,feasible\n"
            "tsp1,102.0,100.0,true\n"
            "tsp2,204.0,200.0,true\n"
            "tsp3,150.0,150.0,false\n",
            encoding="utf-8",
        )
        with co_csv.open("r", encoding="utf-8") as f:
            co = evaluate_co_optimality_gap(list(csv.DictReader(f)), sense="min")
        assert abs(co["mean_gap_pct"] - 2.0) < 1e-9
        assert co["infeasible_count"] == 1

    print("[OK] consistency_robustness_eval.py self-test passed (consistency/robustness + learned Bloom + CO gap).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate learning-augmented algorithms, learned Bloom filters, and CO gaps.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in deterministic verification tests.")
    sub = parser.add_subparsers(dest="cmd")

    p_pr = sub.add_parser("predictions", help="Evaluate consistency/robustness CSV (eta,algo_cost,opt_cost,classic_cost).")
    p_pr.add_argument("--input", required=True)
    p_pr.set_defaults(func=cmd_predictions)

    p_bl = sub.add_parser("bloom", help="Audit total byte budget of a Learned Bloom Filter vs. classical Bloom filter.")
    p_bl.add_argument("--n-keys", type=int, required=True)
    p_bl.add_argument("--target-fpr", type=float, required=True)
    p_bl.add_argument("--model-bytes", type=int, required=True)
    p_bl.add_argument("--fn-rate", type=float, required=True, help="Model false-negative rate sent to backup filter.")
    p_bl.add_argument("--model-fpr", type=float, required=True, help="Model false-positive rate on negative queries.")
    p_bl.set_defaults(func=cmd_bloom)

    p_co = sub.add_parser("co-gap", help="Compute Combinatorial Optimization Optimality Gap (%%) and feasibility rate.")
    p_co.add_argument("--input", required=True)
    p_co.add_argument("--sense", choices=["min", "max"], default="min")
    p_co.set_defaults(func=cmd_co_gap)

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if not hasattr(args, "func"):
        parser.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
