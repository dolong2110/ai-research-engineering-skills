#!/usr/bin/env python3
"""Audit OpenReview rebuttal drafts (character budget, zero dropped reviewer items,
diplomatic tone, and concrete revision pointers) and peer-review drafts (rubric
completeness, actionable questions, and constructive tone).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

DEFENSIVE_REBUTTAL_PATTERNS = [
    (
        r"\breviewer\s+(?:clearly\s+)?misunderstood\b",
        "Defensive tone ('reviewer misunderstood') — reframe neutrally ('our exposition in Sec. X was unclear; to clarify...').",
    ),
    (
        r"\bas\s+(?:we\s+)?already\s+(?:clearly\s+)?stated\b",
        "Dismissive pointer ('as we already clearly stated') — thank the reviewer and state how you made it more prominent.",
    ),
    (
        r"\b(?:completely|totally)\s+out\s+of\s+scope\b",
        "Abrupt dismissal ('completely out of scope') — justify the scope boundary via problem definition or run a lightweight probe.",
    ),
    (
        r"\bunreasonable\s+(?:request|demand|expectation)\b",
        "Confrontational wording ('unreasonable request') — explain compute/scope constraints neutrally.",
    ),
    (
        r"\bwe\s+will\s+(?:add|include|run)\s+this\s+in\s+(?:the\s+)?camera[- ]ready\b",
        "Unverified promise ('will add in camera-ready') — prefer reporting concrete rebuttal results or revised PDF text now.",
    ),
]

TOXIC_REVIEW_PATTERNS = [
    (
        r"\b(?:this\s+paper\s+is\s+(?:garbage|useless|trivial|worthless)|authors\s+(?:clearly\s+)?lack\s+basic)\b",
        "Non-constructive / ad hominem phrasing — critique specific technical claims and evidence objectively.",
    ),
]

REQUIRED_REVIEW_SECTIONS: list[tuple[str, str]] = [
    ("summary", r"(?:^|\n)#+\s*summary\b|\*\*summary\*\*"),
    ("strengths", r"(?:^|\n)#+\s*strengths?\b|\*\*strengths?\*\*"),
    ("weaknesses", r"(?:^|\n)#+\s*weaknesses?\b|\*\*weaknesses?\*\*"),
    ("questions", r"(?:^|\n)#+\s*questions?\b|\*\*questions?\*\*"),
    ("limitations_or_ethics", r"\b(?:limitations?|broader\s+impact|ethics|reproducibility)\b"),
    ("scores_or_rating", r"\b(?:overall|rating|score|soundness|confidence)\s*[:=]\s*\d"),
]


def audit_rebuttal(
    text: str, expected_ids: list[str], max_chars: int = 5000
) -> dict[str, Any]:
    """Audit a rebuttal Markdown/text file for char budget, item coverage, tone, and edit pointers."""
    warnings: list[str] = []
    char_count = len(text)
    if char_count > max_chars:
        warnings.append(
            f"[BUDGET] Rebuttal is {char_count} characters, exceeding limit of {max_chars} (+{char_count - max_chars} chars)."
        )

    missing_ids = [
        item_id
        for item_id in expected_ids
        if not re.search(rf"\b{re.escape(item_id)}\b", text, re.IGNORECASE)
    ]
    if missing_ids:
        warnings.append(f"[COVERAGE] Unaddressed reviewer item ID(s): {', '.join(missing_ids)}")

    for lineno, line in enumerate(text.splitlines(), 1):
        for pat, msg in DEFENSIVE_REBUTTAL_PATTERNS:
            if re.search(pat, line, re.IGNORECASE):
                warnings.append(f"L{lineno} [TONE] {msg}")
        if re.search(r"\b(?:TODO|TBD|FIXME)\b", line):
            warnings.append(f"L{lineno} [DRAFT] Unresolved placeholder in rebuttal: {line.strip()[:80]}")

    has_revision_pointer = bool(
        re.search(
            r"\b(?:Sec(?:tion)?\.?\s*\d|Table\s+(?:R?\d)|Fig(?:ure)?\.?\s*(?:R?\d)|Appendix\s+[A-Z0-9]|Line\s+\d|blue\s+text|revised\s+PDF)\b",
            text,
            re.IGNORECASE,
        )
    )
    if not has_revision_pointer:
        warnings.append(
            "[EVIDENCE] No explicit manuscript revision pointer (Sec. X / Table R1 / Appendix A / revised PDF) found."
        )

    return {
        "mode": "rebuttal",
        "char_count": char_count,
        "max_chars": max_chars,
        "expected_ids": expected_ids,
        "missing_ids": missing_ids,
        "warning_count": len(warnings),
        "warnings": warnings,
    }


def audit_review(text: str) -> dict[str, Any]:
    """Audit a peer-review draft for venue rubric completeness, grounding pointers, and constructive tone."""
    warnings: list[str] = []
    missing_sections: list[str] = []
    for name, pat in REQUIRED_REVIEW_SECTIONS:
        if not re.search(pat, text, re.IGNORECASE):
            missing_sections.append(name)
            warnings.append(f"[RUBRIC] Missing required review element: '{name}'.")

    for lineno, line in enumerate(text.splitlines(), 1):
        for pat, msg in TOXIC_REVIEW_PATTERNS:
            if re.search(pat, line, re.IGNORECASE):
                warnings.append(f"L{lineno} [TONE] {msg}")
        if re.search(r"\b(?:TODO|TBD|FIXME)\b", line):
            warnings.append(f"L{lineno} [DRAFT] Unresolved placeholder in review.")

    has_grounding_ref = bool(
        re.search(
            r"\b(?:Sec(?:tion)?\.?\s*\d|Table\s+\d|Fig(?:ure)?\.?\s*\d|Eq(?:uation)?\.?\s*\(?\d|Line\s+\d|Appendix\s+[A-Z0-9])\b",
            text,
            re.IGNORECASE,
        )
    )
    if not has_grounding_ref:
        warnings.append(
            "[GROUNDING] Review contains no specific section, table, figure, equation, or line citations."
        )

    return {
        "mode": "review",
        "word_count": len(text.split()),
        "missing_sections": missing_sections,
        "warning_count": len(warnings),
        "warnings": warnings,
    }


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        # 1. Bad rebuttal: drops R1-Q1, defensive tone, exceeds char budget
        bad_reb = (
            "Addressing R1-W1: The reviewer clearly misunderstood our method. "
            "As we already clearly stated, we will add this in the camera-ready version. "
            + ("filler " * 80)
        )
        bad_rep = audit_rebuttal(bad_reb, expected_ids=["R1-W1", "R1-Q1"], max_chars=200)
        tags = {t for w in bad_rep["warnings"] for t in ("[BUDGET]", "[COVERAGE]", "[TONE]", "[EVIDENCE]") if t in w}
        assert tags == {"[BUDGET]", "[COVERAGE]", "[TONE]", "[EVIDENCE]"}, bad_rep

        # 2. Good rebuttal: covers all IDs, constructive, under budget, cites revised table
        good_reb = (
            "We thank Reviewer 1 for the constructive feedback.\n"
            "- **R1-W1 (Matched-budget baseline)**: We added a token-matched baseline in Table R1 (Global Response) "
            "and updated Section 4.2 (blue text in the revised PDF).\n"
            "- **R1-Q1 (Calibration sensitivity)**: Appendix B now reports sensitivity across n_dev in {30, 60, 120}.\n"
        )
        good_rep = audit_rebuttal(good_reb, expected_ids=["R1-W1", "R1-Q1"], max_chars=5000)
        assert good_rep["warning_count"] == 0, good_rep

        # 3. Bad review vs Good review
        bad_rev = audit_review("This paper is trivial and lacks baselines.")
        assert bad_rev["warning_count"] >= 6, bad_rev

        good_rev = audit_review(
            "## Summary\nThis paper analyzes reasoning loops under token budgets.\n"
            "## Strengths\nClean experimental design across 8 models (Table 1).\n"
            "## Weaknesses\nMajor: Section 3.2 omits calibration sensitivity on small dev sets.\n"
            "## Questions\nQ1: How sensitive is Equation (2) to n_dev < 30?\n"
            "## Limitations\nLimitations in Section 6 honestly discuss parity on SmolLM3.\n"
            "Soundness: 3 | Presentation: 4 | Contribution: 3 | Overall: 7 | Confidence: 4\n"
        )
        assert good_rev["warning_count"] == 0, good_rev

        # Ensure temp dir path exercises file loading path as well
        p = tmp_dir / "reb.md"
        p.write_text(good_reb, encoding="utf-8")
        assert audit_rebuttal(p.read_text(encoding="utf-8"), ["R1-W1", "R1-Q1"])["warning_count"] == 0

    print("[OK] audit_rebuttal_and_review.py self-test passed (rebuttal + review recall and zero-FP checks).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit conference rebuttals and peer reviews.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests.")
    subparsers = parser.add_subparsers(dest="command")

    p_reb = subparsers.add_parser("rebuttal", help="Audit an OpenReview / journal rebuttal draft.")
    p_reb.add_argument("--file", required=True, help="Path to rebuttal Markdown/text file.")
    p_reb.add_argument(
        "--expected-ids",
        default="",
        help="Comma-separated reviewer point IDs that must be addressed (e.g. R1-W1,R1-Q1).",
    )
    p_reb.add_argument("--max-chars", type=int, default=5000, help="Character budget ceiling (default: 5000).")
    p_reb.add_argument("--json-out", default=None, help="Optional JSON report path.")
    p_reb.add_argument("--strict", action="store_true", help="Exit 1 if any warnings are detected.")

    p_rev = subparsers.add_parser("review", help="Audit a peer-review draft for rubric completeness and tone.")
    p_rev.add_argument("--file", required=True, help="Path to peer-review Markdown/text file.")
    p_rev.add_argument("--json-out", default=None, help="Optional JSON report path.")
    p_rev.add_argument("--strict", action="store_true", help="Exit 1 if any warnings are detected.")

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.command:
        parser.error("Specify subcommand 'rebuttal' or 'review', or pass --self-test.")

    path = Path(args.file).resolve()
    if not path.exists():
        print(f"[FAIL] File not found: {path}")
        return 1
    text = path.read_text(encoding="utf-8", errors="ignore")

    if args.command == "rebuttal":
        expected = [x.strip() for x in args.expected_ids.split(",") if x.strip()]
        report = audit_rebuttal(text, expected_ids=expected, max_chars=args.max_chars)
    else:
        report = audit_review(text)

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"=== {report['mode'].title()} Quality Audit: {path.name} ===")
    if report["mode"] == "rebuttal":
        print(f"Characters: {report['char_count']}/{report['max_chars']}")
    if not report["warnings"]:
        print(f"[OK] Zero {report['mode']} quality warnings detected.")
        return 0

    print(f"Found {report['warning_count']} item(s) to fix:")
    for w in report["warnings"]:
        print(f"  - {w}")
    return 1 if args.strict else 0


if __name__ == "__main__":
    sys.exit(main())
