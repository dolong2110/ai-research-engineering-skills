#!/usr/bin/env python3
"""Unified CLI entrypoint for the 4-tier AI Research & Engineering Skills evaluation suite."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TIERS = {
    "contracts": "evals/eval_contracts.py",
    "fixtures": "evals/eval_fixtures.py",
    "triggers": "evals/eval_triggers.py",
    "rubrics": "evals/eval_rubrics.py",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the 4-tier plugin skill evaluation suite.")
    parser.add_argument(
        "--tier",
        choices=("all", "contracts", "fixtures", "triggers", "rubrics"),
        default="all",
        help="Evaluation tier to execute (default: all).",
    )
    parser.add_argument(
        "--repo",
        default=str(Path(__file__).resolve().parents[1]),
        help="Path to plugin repository root.",
    )
    parser.add_argument("--json-out", default=None, help="Optional path for combined JSON summary report.")
    args = parser.parse_args()

    repo_root = Path(args.repo).resolve()
    selected = list(TIERS.keys()) if args.tier == "all" else [args.tier]
    summaries: dict[str, Any] = {}
    all_passed = True

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for tier in selected:
            script = repo_root / TIERS[tier]
            tmp_json = tmp_dir / f"eval_{tier}.json"
            proc = subprocess.run(
                [sys.executable, "-B", str(script), "--repo", str(repo_root), "--json-out", str(tmp_json)],
                check=False,
            )
            if tmp_json.exists():
                summaries[tier] = json.loads(tmp_json.read_text(encoding="utf-8"))
            else:
                summaries[tier] = {"tier": tier, "passed": proc.returncode == 0}
            if proc.returncode != 0:
                all_passed = False
            print("")

    combined = {"passed": all_passed, "tiers_run": selected, "results": summaries}
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(combined, indent=2), encoding="utf-8")

    if not all_passed:
        print("[FAIL] One or more skill evaluation tiers failed.")
        return 1
    print(f"[OK] All {len(selected)} skill evaluation tier(s) passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
