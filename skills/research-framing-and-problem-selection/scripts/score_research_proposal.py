#!/usr/bin/env python3
"""Score a Markdown or YAML research pitch / pre-registration protocol against
Hamming/Heilmeier framing rigor, falsifiability, steelman baselines, split lock,
and multiple-testing discipline.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

CHECKS: list[tuple[str, str, int, list[str]]] = [
    (
        "problem_and_bottleneck",
        "Explicit problem statement & concrete technical bottleneck",
        15,
        [r"\b(?:bottleneck|failure\s+mode|degrad(?:es?|ation)|limitation|breaks?|gap)\b"],
    ),
    (
        "paper_archetype",
        "Clear paper archetype (Method / Diagnostic / Empirical Law / Theory / Benchmark)",
        10,
        [r"\b(?:archetype|diagnostic|mechanistic|empirical\s+law|theoretical|benchmark|method\s+paper)\b"],
    ),
    (
        "falsifiable_hypothesis",
        "Quantitatively falsifiable hypothesis (with numeric threshold or direction)",
        15,
        [r"\b(?:hypothesis|H1|falsifi|predict(?:s|ion)?)\b", r"(?:\d+(?:\.\d+)?\s*(?:%|pp|x|×|ms|tok)|[<>≤≥]\s*\d)"],
    ),
    (
        "steelman_baseline",
        "Strongest simple baseline / steelman & matched-budget parity",
        15,
        [r"\b(?:steelman|matched[- ]budget|parameter[- ]matched|token[- ]matched|strongest\s+simple|baseline)\b"],
    ),
    (
        "split_and_leakage_lock",
        "Disjoint calibration/dev vs. held-out evaluation split lock",
        15,
        [r"\b(?:disjoint|held[- ]out|dev\s*/?\s*eval|calibration\s+split|validation\s+split|leakage)\b"],
    ),
    (
        "statistical_rigor",
        "Pre-registered statistical test & multiplicity control (e.g., Holm-Bonferroni, bootstrap, McNemar)",
        10,
        [r"\b(?:holm|bonferroni|bootstrap|mcnemar|wilcoxon|paired\s+t-test|confidence\s+interval|multi[- ]seed|alpha\s*=\s*0\.0\d)\b"],
    ),
    (
        "kill_criteria_and_mve",
        "Minimal Viable Experiment (MVE) + explicit GO/KILL or Pivot criteria",
        15,
        [r"\b(?:MVE|minimal\s+viable|kill\s+criter|kill\s+gate|pivot\s+plan|falsif)\b"],
    ),
    (
        "premortem_objections",
        "Pre-mortem reviewer objections & planned controls",
        5,
        [r"\b(?:pre[- ]mortem|reviewer\s+2|objection|confounder|counterfactual|ablation)\b"],
    ),
]

RED_FLAGS: list[tuple[str, str]] = [
    (
        r"\b(?:nobody\s+has\s+combined|first\s+to\s+combine)\b",
        "Possible 'X + Y mashup' framing ('first to combine') — explain the exact technical tension between X and Y.",
    ),
    (
        r"\b(?:tune\s+on\s+(?:the\s+)?test|select\s+best\s+on\s+test|optimize\s+on\s+eval)\b",
        "Test-set leakage hazard detected — lock hyperparameters strictly on validation/dev split.",
    ),
    (
        r"\b(?:TODO|TBD|FIXME)\b",
        "Unfilled placeholder (TODO/TBD/FIXME) in pre-registration protocol.",
    ),
]


def score_proposal_text(text: str) -> dict[str, Any]:
    """Score proposal/pre-registration text out of 100 and emit actionable gaps + red flags."""
    results: list[dict[str, Any]] = []
    earned = 0
    total = sum(weight for _, _, weight, _ in CHECKS)

    for key, label, weight, patterns in CHECKS:
        passed = all(re.search(pat, text, re.IGNORECASE) is not None for pat in patterns)
        if passed:
            earned += weight
        results.append({"id": key, "criterion": label, "weight": weight, "passed": passed})

    red_flags: list[str] = []
    for pat, msg in RED_FLAGS:
        if re.search(pat, text, re.IGNORECASE):
            red_flags.append(msg)

    missing = [r["criterion"] for r in results if not r["passed"]]
    grade = "READY" if earned >= 85 and not red_flags else ("NEEDS_REFINEMENT" if earned >= 60 else "NOT_READY")
    return {
        "score": earned,
        "max_score": total,
        "grade": grade,
        "criteria": results,
        "missing_criteria": missing,
        "red_flags": red_flags,
    }


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        strong = tmp_dir / "strong_prereg.md"
        strong.write_text(
            "# Pre-Registration\n"
            "Paper Archetype: Diagnostic and Method Paper.\n"
            "Bottleneck: Reasoning models loop under strict token budgets.\n"
            "Hypothesis H1: Early entropy routing cuts tokens by >= 50% with < 1.0 pp accuracy loss.\n"
            "Steelman baseline: matched-budget truncation and tuned prompt control.\n"
            "Data split: disjoint 60-prompt calibration split and 450-prompt held-out eval split.\n"
            "Stats: Exact McNemar test with Holm-Bonferroni correction at alpha = 0.05 across 4 pairs and 10,000 bootstrap resamples.\n"
            "MVE & Kill Criterion: If loop reduction on 1B model is < 20%, trigger pivot plan to pure diagnostic paper.\n"
            "Pre-mortem: Reviewer 2 objection on parameter confounders addressed via counterfactual ablation.\n",
            encoding="utf-8",
        )
        strong_rep = score_proposal_text(strong.read_text(encoding="utf-8"))
        assert strong_rep["score"] == 100 and strong_rep["grade"] == "READY" and not strong_rep["red_flags"], strong_rep

        weak = tmp_dir / "weak_pitch.md"
        weak.write_text(
            "We are the first to combine LoRA and MoE for chat. We will tune on the test set. TODO fill metrics.\n",
            encoding="utf-8",
        )
        weak_rep = score_proposal_text(weak.read_text(encoding="utf-8"))
        assert weak_rep["grade"] == "NOT_READY" and len(weak_rep["red_flags"]) == 3, weak_rep

    print(
        f"[OK] score_research_proposal.py self-test passed "
        f"(strong={strong_rep['score']}/100 READY; weak={weak_rep['score']}/100 NOT_READY with {len(weak_rep['red_flags'])} red flags)."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Score research framing & pre-registration readiness.")
    parser.add_argument("--file", default=None, help="Path to Markdown or YAML research pitch/protocol.")
    parser.add_argument("--json-out", default=None, help="Optional JSON output report path.")
    parser.add_argument("--strict", action="store_true", help="Exit 1 unless grade is READY.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.file:
        parser.error("--file is required unless --self-test is set.")

    path = Path(args.file).resolve()
    if not path.exists():
        print(f"[FAIL] File not found: {path}")
        return 1

    report = score_proposal_text(path.read_text(encoding="utf-8", errors="ignore"))
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"=== Research Framing & Pre-Registration Audit: {path.name} ===")
    print(f"Score: {report['score']}/{report['max_score']}  |  Grade: {report['grade']}")
    if report["missing_criteria"]:
        print("Missing / Weak Elements:")
        for item in report["missing_criteria"]:
            print(f"  - [GAP] {item}")
    if report["red_flags"]:
        print("Red Flags:")
        for flag in report["red_flags"]:
            print(f"  - [RED_FLAG] {flag}")
    if not report["missing_criteria"] and not report["red_flags"]:
        print("[OK] Protocol satisfies all Hamming/Heilmeier framing, steelman, split-lock, and kill-gate checks.")
    return 1 if (args.strict and report["grade"] != "READY") else 0


if __name__ == "__main__":
    sys.exit(main())
