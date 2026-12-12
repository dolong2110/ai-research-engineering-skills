#!/usr/bin/env python3
"""Audit VLM grounding/hallucination logs and extract generative CFG/NFE Pareto frontiers."""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
import tempfile
from typing import Dict, List, Sequence, Tuple


def _to_bool(val: object) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    text = str(val).strip().lower()
    if text in {"1", "true", "yes", "y", "present"}:
        return True
    if text in {"0", "false", "no", "n", "absent"}:
        return False
    raise ValueError(f"Cannot parse boolean label from {val!r}")


def evaluate_hallucination_rows(rows: Sequence[Dict[str, object]]) -> Dict[str, float]:
    """Compute accuracy, precision, recall, F1, yes-bias, hallucination rate, and visual gain."""
    if not rows:
        raise ValueError("Input JSONL contains no rows.")

    tp = fp = tn = fn = 0
    yes_preds = 0
    blind_correct = 0
    blind_total = 0

    for row in rows:
        gold = _to_bool(row["label"])
        pred = _to_bool(row["pred"])
        if pred:
            yes_preds += 1
        if gold and pred:
            tp += 1
        elif not gold and pred:
            fp += 1
        elif not gold and not pred:
            tn += 1
        else:
            fn += 1

        if "blind_pred" in row and row["blind_pred"] is not None:
            blind_total += 1
            if _to_bool(row["blind_pred"]) == gold:
                blind_correct += 1

    n = len(rows)
    acc = (tp + tn) / n
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    yes_ratio = yes_preds / n
    neg_total = fp + tn
    hallucination_rate = fp / neg_total if neg_total > 0 else 0.0
    blind_acc = (blind_correct / blind_total) if blind_total > 0 else float("nan")
    visual_gain = (acc - blind_acc) if blind_total > 0 else float("nan")

    return {
        "n": float(n),
        "accuracy": acc,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "yes_ratio": yes_ratio,
        "hallucination_rate": hallucination_rate,
        "blind_n": float(blind_total),
        "blind_accuracy": blind_acc,
        "visual_gain": visual_gain,
    }


def extract_pareto_frontier(
    rows: Sequence[Dict[str, str]],
    x_col: str,
    x_dir: str,
    y_col: str,
    y_dir: str,
) -> List[Dict[str, str]]:
    """Return non-dominated rows optimizing (x_col, y_col) in directions x_dir, y_dir."""
    parsed: List[Tuple[float, float, Dict[str, str]]] = []
    for row in rows:
        xv = float(row[x_col])
        yv = float(row[y_col])
        sx = xv if x_dir == "max" else -xv
        sy = yv if y_dir == "max" else -yv
        parsed.append((sx, sy, dict(row)))

    frontier: List[Dict[str, str]] = []
    for i, (sx_i, sy_i, row_i) in enumerate(parsed):
        dominated = False
        for j, (sx_j, sy_j, _) in enumerate(parsed):
            if i == j:
                continue
            if sx_j >= sx_i and sy_j >= sy_i and (sx_j > sx_i or sy_j > sy_i):
                dominated = True
                break
        if not dominated:
            frontier.append(row_i)

    frontier.sort(key=lambda r: float(r[x_col]), reverse=(x_dir == "max"))
    return frontier


def cmd_hallucination(args: argparse.Namespace) -> int:
    path = pathlib.Path(args.input)
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    m = evaluate_hallucination_rows(rows)
    print(f"=== VLM Grounding & Hallucination Audit ({int(m['n'])} items) ===")
    print(f"Accuracy           : {m['accuracy'] * 100:.2f}%")
    print(f"Precision / Recall : {m['precision'] * 100:.2f}% / {m['recall'] * 100:.2f}% (F1 = {m['f1'] * 100:.2f}%)")
    print(f"Yes-Prediction Rate: {m['yes_ratio'] * 100:.1f}% | False-Positive Hallucination Rate: {m['hallucination_rate'] * 100:.2f}%")
    if abs(m["yes_ratio"] - 0.5) > 0.15:
        print("[WARN] Strong yes/no prediction skew (>15% away from 50%) — inspect decision threshold or prompt bias.")
    if m["blind_n"] > 0:
        print(
            f"Blind (Text-Only)  : {m['blind_accuracy'] * 100:.2f}% (n={int(m['blind_n'])}) -> Visual Grounding Gain = {m['visual_gain'] * 100:+.2f}%"
        )
        if m["visual_gain"] < 0.05:
            print("[WARN] Visual grounding gain < +5.0% over text-only blind baseline — check for language-prior shortcuts!")
    return 0


def cmd_pareto(args: argparse.Namespace) -> int:
    path = pathlib.Path(args.input)
    with path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        print("[FAIL] Empty sweep CSV.", file=sys.stderr)
        return 1
    frontier = extract_pareto_frontier(rows, args.x_col, args.x_dir, args.y_col, args.y_dir)
    print(
        f"=== Generative Pareto Frontier ({len(frontier)}/{len(rows)} non-dominated points; {args.x_col} {args.x_dir}, {args.y_col} {args.y_dir}) ==="
    )
    cols = list(rows[0].keys())
    print("| " + " | ".join(cols) + " |")
    print("| " + " | ".join("---" for _ in cols) + " |")
    for row in frontier:
        print("| " + " | ".join(str(row[c]) for c in cols) + " |")
    return 0


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        pope = pathlib.Path(tmp) / "pope.jsonl"
        sample_rows = [
            {"id": "1", "label": "yes", "pred": "yes", "blind_pred": "yes"},
            {"id": "2", "label": "yes", "pred": "yes", "blind_pred": "no"},
            {"id": "3", "label": "yes", "pred": "yes", "blind_pred": "no"},
            {"id": "4", "label": "no", "pred": "no", "blind_pred": "yes"},
            {"id": "5", "label": "no", "pred": "no", "blind_pred": "yes"},
            {"id": "6", "label": "no", "pred": "yes", "blind_pred": "yes"},
        ]
        pope.write_text("\n".join(json.dumps(r) for r in sample_rows) + "\n", encoding="utf-8")
        m = evaluate_hallucination_rows(sample_rows)
        assert abs(m["accuracy"] - 5 / 6) < 1e-9
        assert abs(m["hallucination_rate"] - 1 / 3) < 1e-9
        assert m["visual_gain"] > 0.4

        sweep = pathlib.Path(tmp) / "cfg.csv"
        sweep.write_text(
            "config,cfg,nfe,fid,clip_score\n"
            "a,1.5,20,14.2,0.28\n"
            "b,3.0,20,8.5,0.31\n"
            "c,5.0,20,9.1,0.33\n"
            "d,7.5,20,12.0,0.30\n",
            encoding="utf-8",
        )
        with sweep.open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        front = extract_pareto_frontier(rows, "fid", "min", "clip_score", "max")
        front_ids = {r["config"] for r in front}
        assert front_ids == {"b", "c"}, f"Unexpected frontier: {front_ids}"

    print("[OK] multimodal_eval_audit.py self-test passed (VLM hallucination + visual gain + CFG Pareto frontier).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit VLM hallucinations and extract generative Pareto frontiers.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in deterministic verification tests.")
    sub = parser.add_subparsers(dest="cmd")

    p_hal = sub.add_parser("hallucination", help="Audit binary VLM grounding/hallucination JSONL predictions.")
    p_hal.add_argument("--input", required=True, help="JSONL with fields label, pred, and optional blind_pred.")
    p_hal.set_defaults(func=cmd_hallucination)

    p_par = sub.add_parser("pareto", help="Extract non-dominated Pareto frontier from CFG/NFE sweep CSV.")
    p_par.add_argument("--input", required=True, help="CSV with sweep rows.")
    p_par.add_argument("--x-col", required=True, help="First objective column (e.g., fid or latency_ms).")
    p_par.add_argument("--x-dir", choices=["min", "max"], default="min")
    p_par.add_argument("--y-col", required=True, help="Second objective column (e.g., clip_score or accuracy).")
    p_par.add_argument("--y-dir", choices=["min", "max"], default="max")
    p_par.set_defaults(func=cmd_pareto)

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if not hasattr(args, "func"):
        parser.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
