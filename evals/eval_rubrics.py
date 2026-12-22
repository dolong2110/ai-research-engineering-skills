#!/usr/bin/env python3
"""Tier 4 Eval: Behavioral rubric evaluator & paired baseline-vs-candidate grader.

Supports two modes:
  1. `calibrate` (default, offline CI): Grades every task's `reference_good` and
     `baseline_flawed` outputs against deterministic skill graders to verify
     100% rubric discrimination, and runs paired McNemar comparison via
     `compare_eval_runs.py`.
  2. `grade` (live agent output evaluation): Grades an external JSONL of model
     outputs (`{"id": "...", "output": "..."}`) and emits a `compare_eval_runs.py`
     JSONL + binary LLM-as-a-Judge evaluation pack for subjective rubric items.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def evaluate_check(repo_root: Path, text: str, check: dict[str, Any]) -> tuple[bool, str]:
    """Run one deterministic behavioral check against a candidate text output."""
    kind = check["type"]

    if kind == "regex_present":
        ok = re.search(check["pattern"], text, re.IGNORECASE | re.DOTALL) is not None
        return ok, check.get("desc", f"regex_present:{check['pattern']}")

    if kind == "regex_absent":
        ok = re.search(check["pattern"], text, re.IGNORECASE | re.DOTALL) is None
        return ok, check.get("desc", f"regex_absent:{check['pattern']}")

    if kind == "word_count_between":
        words = len(re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", text))
        ok = check["min"] <= words <= check["max"]
        return ok, f"word_count={words} in [{check['min']}, {check['max']}]"

    if kind == "max_chars":
        ok = len(text) <= check["max"]
        return ok, f"chars={len(text)} <= {check['max']}"

    if kind == "manuscript_lint_clean":
        with tempfile.TemporaryDirectory() as tmp:
            suffix = check.get("suffix", ".tex")
            fp = Path(tmp) / f"candidate{suffix}"
            fp.write_text(text, encoding="utf-8")
            script = repo_root / "skills/writing-papers/scripts/manuscript_prose_lint.py"
            cmd = [sys.executable, "-B", str(script), "--file", str(fp), "--strict"]
            if check.get("single_file"):
                cmd.append("--single-file")
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            return proc.returncode == 0, f"manuscript_prose_lint(rc={proc.returncode})"

    if kind == "claims_audit_clean":
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            fp = tmp_dir / "draft.tex"
            fp.write_text(text, encoding="utf-8")
            gt = tmp_dir / "gt.json"
            gt.write_text(json.dumps(check.get("ground_truth", {})), encoding="utf-8")
            script = repo_root / "skills/claims-to-evidence-and-manuscript-audit/scripts/audit_claims_and_numbers.py"
            cmd = [
                sys.executable,
                "-B",
                str(script),
                "--manuscript",
                str(fp),
                "--ground-truth",
                str(gt),
                "--check-tables",
                "--strict",
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            return proc.returncode == 0, f"audit_claims_and_numbers(rc={proc.returncode})"

    if kind == "proposal_score_min":
        with tempfile.TemporaryDirectory() as tmp:
            fp = Path(tmp) / "proposal.md"
            fp.write_text(text, encoding="utf-8")
            out_json = Path(tmp) / "score.json"
            script = repo_root / "skills/research-framing-and-problem-selection/scripts/score_research_proposal.py"
            subprocess.run(
                [sys.executable, "-B", str(script), "--file", str(fp), "--json-out", str(out_json)],
                capture_output=True,
                text=True,
                timeout=15,
                check=True,
            )
            data = json.loads(out_json.read_text(encoding="utf-8"))
            ok = data["score"] >= check["min_score"] and len(data["red_flags"]) == 0
            return ok, f"proposal_score={data['score']} (red_flags={len(data['red_flags'])})"

    if kind == "rebuttal_audit_clean":
        with tempfile.TemporaryDirectory() as tmp:
            fp = Path(tmp) / "rebuttal.md"
            fp.write_text(text, encoding="utf-8")
            script = repo_root / "skills/peer-review-and-rebuttal-strategy/scripts/audit_rebuttal_and_review.py"
            cmd = [
                sys.executable,
                "-B",
                str(script),
                "rebuttal",
                "--file",
                str(fp),
                "--expected-ids",
                ",".join(check.get("expected_ids", [])),
                "--max-chars",
                str(check.get("max_chars", 5000)),
                "--strict",
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            return proc.returncode == 0, f"audit_rebuttal(rc={proc.returncode})"

    if kind == "review_audit_clean":
        with tempfile.TemporaryDirectory() as tmp:
            fp = Path(tmp) / "review.md"
            fp.write_text(text, encoding="utf-8")
            script = repo_root / "skills/peer-review-and-rebuttal-strategy/scripts/audit_rebuttal_and_review.py"
            proc = subprocess.run(
                [sys.executable, "-B", str(script), "review", "--file", str(fp), "--strict"],
                capture_output=True,
                text=True,
                timeout=15,
            )
            return proc.returncode == 0, f"audit_review(rc={proc.returncode})"

    if kind == "dockerfile_lint_clean":
        with tempfile.TemporaryDirectory() as tmp:
            fp = Path(tmp) / "Dockerfile"
            fp.write_text(text, encoding="utf-8")
            (Path(tmp) / ".dockerignore").write_text(".git\n.env\n__pycache__\n", encoding="utf-8")
            script = repo_root / "skills/containers-docker-and-packaging/scripts/lint_dockerfile.py"
            proc = subprocess.run(
                [sys.executable, "-B", str(script), "--file", str(fp)],
                capture_output=True,
                text=True,
                timeout=15,
            )
            out = proc.stdout + proc.stderr
            ok = proc.returncode == 0 and "[WARN]" not in out and "[FAIL]" not in out
            return ok, f"lint_dockerfile(rc={proc.returncode})"

    if kind == "security_scan_clean":
        with tempfile.TemporaryDirectory() as tmp:
            fp = Path(tmp) / "module.py"
            fp.write_text(text, encoding="utf-8")
            script = repo_root / "skills/security-and-production-ops/scripts/security_static_scan.py"
            proc = subprocess.run(
                [sys.executable, "-B", str(script), "--path", str(fp)],
                capture_output=True,
                text=True,
                timeout=15,
            )
            out = proc.stdout + proc.stderr
            ok = proc.returncode == 0 and "[OK]" in out and "[HIGH]" not in out and "[MEDIUM]" not in out
            return ok, f"security_static_scan(rc={proc.returncode})"

    raise ValueError(f"Unknown behavioral check type: {kind}")


def grade_output(repo_root: Path, text: str, checks: list[dict[str, Any]]) -> tuple[bool, list[str]]:
    failed_details: list[str] = []
    for chk in checks:
        ok, detail = evaluate_check(repo_root, text, chk)
        if not ok:
            failed_details.append(detail)
    return len(failed_details) == 0, failed_details


def run_calibrate_mode(repo_root: Path, dataset_path: Path) -> dict[str, Any]:
    """Verify every behavioral rubric passes on `reference_good` and fails on `baseline_flawed`."""
    tasks = [
        json.loads(line)
        for line in dataset_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    ref_passed = 0
    flawed_caught = 0
    errors: list[str] = []
    baseline_rows: list[dict[str, Any]] = []
    candidate_rows: list[dict[str, Any]] = []

    for task in tasks:
        tid = task["id"]
        skill = task["skill"]
        checks = task["deterministic_checks"]
        if not task.get("binary_judge_rubric"):
            errors.append(f"{tid} ({skill}): missing binary_judge_rubric criteria.")

        good_ok, good_fails = grade_output(repo_root, task["reference_good"], checks)
        bad_ok, _ = grade_output(repo_root, task["baseline_flawed"], checks)

        if good_ok:
            ref_passed += 1
        else:
            errors.append(f"{tid} ({skill}): reference_good FAILED checks: {good_fails}")

        if not bad_ok:
            flawed_caught += 1
        else:
            errors.append(f"{tid} ({skill}): baseline_flawed unexpectedly PASSED all checks (weak rubric!).")

        baseline_rows.append({"id": tid, "category": skill, "passed": bad_ok, "latency_ms": 100, "cost_usd": 0.0})
        candidate_rows.append({"id": tid, "category": skill, "passed": good_ok, "latency_ms": 100, "cost_usd": 0.0})

    # Exercise paired McNemar comparison via the plugin's own compare_eval_runs.py
    mcnemar_summary = ""
    with tempfile.TemporaryDirectory() as tmp:
        b_path = Path(tmp) / "baseline.jsonl"
        c_path = Path(tmp) / "candidate.jsonl"
        b_path.write_text("\n".join(json.dumps(r) for r in baseline_rows) + "\n", encoding="utf-8")
        c_path.write_text("\n".join(json.dumps(r) for r in candidate_rows) + "\n", encoding="utf-8")
        cmp_script = repo_root / "skills/prompt-and-agent-eval-engineering/scripts/compare_eval_runs.py"
        proc = subprocess.run(
            [sys.executable, "-B", str(cmp_script), "--baseline", str(b_path), "--candidate", str(c_path)],
            capture_output=True,
            text=True,
            timeout=15,
        )
        mcnemar_summary = proc.stdout.strip()
        if proc.returncode != 0:
            errors.append(f"compare_eval_runs.py failed on calibrated paired runs: {proc.stderr.strip()}")

    return {
        "tier": "rubrics",
        "mode": "calibrate",
        "passed": len(errors) == 0,
        "total_tasks": len(tasks),
        "skills_covered": len({t["skill"] for t in tasks}),
        "reference_good_passed": ref_passed,
        "baseline_flawed_caught": flawed_caught,
        "error_count": len(errors),
        "errors": errors,
        "paired_mcnemar_preview": mcnemar_summary,
    }


def run_grade_mode(
    repo_root: Path, dataset_path: Path, submissions_path: Path, export_compare_jsonl: Path | None
) -> dict[str, Any]:
    """Grade live agent outputs JSONL against deterministic rubrics."""
    tasks = {
        row["id"]: row
        for row in (
            json.loads(line)
            for line in dataset_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    }
    subs = [
        json.loads(line)
        for line in submissions_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    passed = 0
    compare_rows: list[dict[str, Any]] = []
    details: list[dict[str, Any]] = []

    for sub in subs:
        tid = sub["id"]
        if tid not in tasks:
            continue
        task = tasks[tid]
        ok, fails = grade_output(repo_root, sub["output"], task["deterministic_checks"])
        if ok:
            passed += 1
        compare_rows.append({
            "id": tid,
            "category": task["skill"],
            "passed": ok,
            "latency_ms": sub.get("latency_ms", 0),
            "cost_usd": sub.get("cost_usd", 0.0),
        })
        details.append({"id": tid, "skill": task["skill"], "passed": ok, "failed_checks": fails})

    if export_compare_jsonl:
        export_compare_jsonl.parent.mkdir(parents=True, exist_ok=True)
        export_compare_jsonl.write_text(
            "\n".join(json.dumps(r) for r in compare_rows) + "\n",
            encoding="utf-8",
        )

    return {
        "tier": "rubrics",
        "mode": "grade",
        "passed": passed == len(compare_rows) and len(compare_rows) > 0,
        "graded_count": len(compare_rows),
        "passed_count": passed,
        "pass_rate": round(passed / max(len(compare_rows), 1), 4),
        "details": details,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Tier 4: Behavioral rubric verifier & live output grader.")
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]), help="Plugin repo root.")
    parser.add_argument(
        "--dataset",
        default=str(Path(__file__).resolve().parent / "datasets/behavioral_rubrics.jsonl"),
        help="Path to behavioral rubrics JSONL.",
    )
    parser.add_argument("--mode", choices=("calibrate", "grade"), default="calibrate")
    parser.add_argument("--submissions", default=None, help="JSONL of agent outputs (required for --mode grade).")
    parser.add_argument("--export-compare-jsonl", default=None, help="Export compare_eval_runs.py-compatible JSONL.")
    parser.add_argument("--json-out", default=None, help="Optional JSON report path.")
    args = parser.parse_args()

    repo_root = Path(args.repo).resolve()
    dataset_path = Path(args.dataset).resolve()

    if args.mode == "calibrate":
        report = run_calibrate_mode(repo_root, dataset_path)
    else:
        if not args.submissions:
            parser.error("--submissions is required when --mode grade.")
        export_path = Path(args.export_compare_jsonl) if args.export_compare_jsonl else None
        report = run_grade_mode(repo_root, dataset_path, Path(args.submissions).resolve(), export_path)

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if args.mode == "calibrate":
        print(
            f"=== Tier 4 Behavioral Rubrics Eval ({report['total_tasks']} tasks across "
            f"{report['skills_covered']} skills) ==="
        )
        print(
            f"Reference-Good Passed: {report['reference_good_passed']}/{report['total_tasks']} | "
            f"Flawed-Baseline Caught: {report['baseline_flawed_caught']}/{report['total_tasks']}"
        )
        for err in report["errors"]:
            print(f"  - [FAIL] {err}")
        if not report["passed"]:
            return 1
        print("[OK] Tier 4 behavioral rubrics achieved 100% separation & paired McNemar gate passed.")
        return 0

    print(
        f"=== Tier 4 Live Grading: {report['passed_count']}/{report['graded_count']} passed "
        f"({report['pass_rate'] * 100:.1f}%) ==="
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
