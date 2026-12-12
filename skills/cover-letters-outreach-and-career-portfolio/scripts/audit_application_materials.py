#!/usr/bin/env python3
"""Audit cover letters, cold outreach emails, and LinkedIn bios for length, clichés, and copy-paste leaks."""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
from typing import Dict, List, Optional, Sequence, Tuple

WORD_BUDGETS: Dict[str, Tuple[int, int]] = {
    "cover-letter": (180, 380),
    "cold-email": (50, 165),
    "linkedin-about": (80, 280),
}

CLICHE_OPENERS = [
    r"\bi am writing to express\b",
    r"\bto whom it may concern\b",
    r"\bdear sir or madam\b",
    r"\bplease find attached my resume\b",
    r"\bhit the ground running\b",
    r"\bfast[- ]paced environment\b",
    r"\bpassionate about\b",
    r"\bresults[- ]driven\b",
    r"\bdelve(?:s|d|ing)?\b",
    r"\btapestry\b",
    r"\btestament\b",
    r"\bthrilled to apply\b",
]

PLACEHOLDER_RE = re.compile(
    r"\[(?:Company|Role|Team|Name|Manager|PI|Date|Link|Title)[^\]]*\]|\b(?:TODO|TBD|FIXME|XXX)\b",
    re.IGNORECASE,
)


def audit_material(
    text: str,
    kind: str = "cover-letter",
    target_company: Optional[str] = None,
    forbidden_companies: Optional[Sequence[str]] = None,
) -> Dict[str, object]:
    """Audit application prose and return structured warnings and errors."""
    words = re.findall(r"\b\w+\b", text)
    word_count = len(words)
    min_w, max_w = WORD_BUDGETS[kind]

    errors: List[str] = []
    warnings: List[str] = []

    if word_count < min_w:
        warnings.append(f"Word count ({word_count}) is below recommended {kind} range ({min_w}-{max_w} words).")
    elif word_count > max_w:
        warnings.append(f"Word count ({word_count}) exceeds recommended {kind} range ({min_w}-{max_w} words) — tighten for skimmability.")

    for pat in CLICHE_OPENERS:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            warnings.append(f"Cliché/filler phrase found: '{m.group(0)}'.")

    placeholders = [m.group(0) for m in PLACEHOLDER_RE.finditer(text)]
    if placeholders:
        errors.append(f"Unfilled placeholder(s) remaining: {', '.join(placeholders)}.")

    if target_company:
        if not re.search(re.escape(target_company), text, re.IGNORECASE):
            warnings.append(f"Target company/institution '{target_company}' does not appear in the draft.")

    for other in forbidden_companies or []:
        other_clean = other.strip()
        if not other_clean:
            continue
        if target_company and other_clean.lower() == target_company.lower():
            continue
        if re.search(rf"\b{re.escape(other_clean)}\b", text, re.IGNORECASE):
            errors.append(f"Copy-paste leak detected: mentions '{other_clean}' while targeting '{target_company or 'another org'}'!")

    return {
        "kind": kind,
        "word_count": word_count,
        "errors": errors,
        "warnings": warnings,
    }


def run_self_test() -> int:
    bad_letter = (
        "To whom it may concern, I am writing to express my interest in [Role] at OpenAI. "
        "I am passionate about hitting the ground running in a fast-paced environment."
    )
    res_bad = audit_material(bad_letter, kind="cover-letter", target_company="DeepMind", forbidden_companies=["OpenAI", "Anthropic"])
    assert len(res_bad["errors"]) == 2, f"Expected placeholder + company leak errors, got {res_bad['errors']}"
    assert len(res_bad["warnings"]) >= 5

    good_email = (
        "Hi Prof. Smith, your recent ICLR paper on learning-augmented caching directly overlaps with my thesis work "
        "at University College Dublin. Over the past year I proved tight consistency-robustness bounds for online "
        "paging (arXiv:2601.00001) and built a C++20 benchmark suite achieving 3.1x lower tail latency than LRU. "
        "I am applying for Fall 2026 research internships at ETH Zurich and would value 15 minutes to discuss "
        "potential overlap with your group. Best regards, Alex Rivera."
    )
    res_good = audit_material(good_email, kind="cold-email", target_company="ETH Zurich", forbidden_companies=["MIT"])
    assert not res_good["errors"] and not res_good["warnings"], f"Unexpected issues on clean email: {res_good}"

    print("[OK] audit_application_materials.py self-test passed (word budget + cliché filter + company copy-paste leak guard).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit cover letters, outreach emails, and LinkedIn bios.")
    parser.add_argument("--file", default=None, help="Path to draft .md or .txt file.")
    parser.add_argument("--kind", choices=list(WORD_BUDGETS.keys()), default="cover-letter")
    parser.add_argument("--target-company", default=None, help="Expected company/lab name that should appear.")
    parser.add_argument("--forbidden-companies", default="", help="Comma-separated prior company names to catch copy-paste leaks.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification tests.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.file:
        parser.error("--file is required unless --self-test is set.")

    path = pathlib.Path(args.file).resolve()
    if not path.exists():
        print(f"[FAIL] File not found: {path}")
        return 1

    forbidden = [c.strip() for c in args.forbidden_companies.split(",") if c.strip()]
    rep = audit_material(
        path.read_text(encoding="utf-8", errors="ignore"),
        kind=args.kind,
        target_company=args.target_company,
        forbidden_companies=forbidden,
    )
    print(f"=== Application Material Audit: {path.name} ({rep['kind']}, {rep['word_count']} words) ===")
    for e in rep["errors"]:
        print(f"  [FAIL] {e}")
    for w in rep["warnings"]:
        print(f"  [WARN] {w}")
    if not rep["errors"] and not rep["warnings"]:
        print("[OK] Concise, cliché-free, and free of placeholders or company leaks.")
    return 1 if rep["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
