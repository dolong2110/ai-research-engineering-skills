#!/usr/bin/env python3
"""Audit research manuscripts (.tex/.md) for numeric consistency against ground-truth
result files (.json/.csv/.md/.tex), LaTeX table bolding accuracy, and overclaiming language.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

# Numeric claim tokens in prose: percentages, percentage points, multipliers (e.g., 85.2%, +12.7 pp, 79.2\%, 1.29x)
PROSE_METRIC_RE = re.compile(
    r"(?<![A-Za-z0-9_\\])([+-]?\d+\.\d+)\s*(?:\\?%|pp\b|×|\\times)"
)

OVERCLAIM_PATTERNS = [
    (
        r"\b(?:completely|totally|entirely)\s+eliminat(?:es?|ed|ing)\b",
        "Absolute elimination claim ('completely eliminates') — verify 0/N rate or replace with exact residual rate.",
    ),
    (
        r"\bproves?\s+(?:that\s+)?(?:our|the)\s+(?:method|approach|model|system)\b",
        "Overstrong verb ('proves that our method...') — reserve 'proves' for formal theorems; use 'demonstrates' or 'shows' for empirical results.",
    ),
    (
        r"\buniversally\s+(?:outperforms?|improves?|solves?|eliminates?)\b",
        "Universal claim ('universally outperforms') — scope explicitly to tested benchmarks/models (e.g., 'across 7 of 8 backbones').",
    ),
    (
        r"\bguarantees?\s+(?:optimal|perfect|zero[- ]error)\b",
        "Absolute optimality/zero-error guarantee — verify formal theorem conditions or state empirical bound.",
    ),
    (
        r"\boutperforms?\s+all\s+(?:existing|prior|known)\s+(?:methods|baselines|models)\b",
        "Unbounded superiority claim ('outperforms all existing methods') — restrict to 'all evaluated baselines'.",
    ),
]

FLOAT_RE = re.compile(r"(?<![A-Za-z0-9_])([+-]?\d+(?:\.\d+)?)(?![A-Za-z0-9_])")
TABULAR_BLOCK_RE = re.compile(
    r"\\begin\{tabular\*?\}(?:\{[^}]*\})?\{[^}]*\}(.*?)\\end\{tabular\*?\}",
    re.DOTALL,
)
TEXTBF_NUM_RE = re.compile(r"\\textbf\{([+-]?\d+(?:\.\d+)?)\s*(?:\\?%)?\}")
CELL_NUM_RE = re.compile(r"([+-]?\d+(?:\.\d+)?)")


def strip_tex_comments(text: str) -> list[str]:
    return [re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines()]


def collect_numbers_from_json(obj: Any, out: set[float]) -> None:
    """Recursively collect numeric floats (and percentage-scaled versions if in [0, 1]) from JSON."""
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)) and math.isfinite(obj):
        val = float(obj)
        out.add(val)
        # Many JSON logs store proportions like 0.852 while papers report 85.2%.
        if -1.0 <= val <= 1.0:
            out.add(val * 100.0)
        return
    if isinstance(obj, dict):
        for v in obj.values():
            collect_numbers_from_json(v, out)
    elif isinstance(obj, list):
        for item in obj:
            collect_numbers_from_json(item, out)
    elif isinstance(obj, str):
        for m in FLOAT_RE.finditer(obj):
            try:
                out.add(float(m.group(1)))
            except ValueError:
                pass


def load_ground_truth_numbers(paths: list[Path]) -> set[float]:
    """Extract all numeric values from one or more ground-truth .json, .csv, .md, or .tex files."""
    numbers: set[float] = set()
    for path in paths:
        suffix = path.suffix.lower()
        text = path.read_text(encoding="utf-8", errors="ignore")
        if suffix == ".json":
            data = json.loads(text)
            collect_numbers_from_json(data, numbers)
        elif suffix == ".csv":
            reader = csv.reader(text.splitlines())
            for row in reader:
                for cell in row:
                    for m in FLOAT_RE.finditer(cell):
                        val = float(m.group(1))
                        numbers.add(val)
                        if -1.0 <= val <= 1.0:
                            numbers.add(val * 100.0)
        else:
            lines = strip_tex_comments(text) if suffix == ".tex" else text.splitlines()
            for line in lines:
                for m in FLOAT_RE.finditer(line):
                    val = float(m.group(1))
                    numbers.add(val)
    return numbers


def is_number_grounded(value: float, reference_numbers: set[float], tolerance: float) -> bool:
    """Return True if value (or its magnitude when signed delta is matched) is within tolerance of a reference number."""
    for ref in reference_numbers:
        if abs(ref - value) <= tolerance or abs(abs(ref) - abs(value)) <= tolerance:
            return True
    return False


def audit_prose_numbers(
    lines: list[str], reference_numbers: set[float], tolerance: float, is_tex: bool
) -> tuple[list[str], int, int]:
    """Cross-check decimal %, pp, and multiplier claims in prose against ground-truth numbers."""
    warnings: list[str] = []
    checked = 0
    matched = 0
    in_tabular = False

    for lineno, line in enumerate(lines, 1):
        if is_tex:
            if "\\begin{tabular" in line:
                in_tabular = True
            if "\\end{tabular" in line:
                in_tabular = False
                continue
            if in_tabular:
                continue

        for m in PROSE_METRIC_RE.finditer(line):
            raw_num = m.group(1)
            val = float(raw_num)
            # Skip common confidence level constants (95.0%, 99.0%) unless decimal non-standard
            if val in {95.0, 99.0, 90.0, 100.0, 0.0}:
                continue
            checked += 1
            if is_number_grounded(val, reference_numbers, tolerance):
                matched += 1
            else:
                warnings.append(
                    f"L{lineno} [NUMBER_DRIFT] Claimed value '{m.group(0).strip()}' not found in ground truth within ±{tolerance}: {line.strip()[:90]}"
                )
    return warnings, checked, matched


def audit_overclaiming(lines: list[str]) -> list[str]:
    """Flag uncalibrated causal/universal overclaiming phrases in prose."""
    warnings: list[str] = []
    for lineno, line in enumerate(lines, 1):
        for pat, msg in OVERCLAIM_PATTERNS:
            if re.search(pat, line, re.IGNORECASE):
                warnings.append(f"L{lineno} [OVERCLAIM] {msg}")
    return warnings


def audit_latex_table_bolding(full_tex: str) -> list[str]:
    """Check LaTeX tabular blocks for inconsistent \\textbf{} extrema on columns marked with ↑ or ↓."""
    warnings: list[str] = []
    for idx, match in enumerate(TABULAR_BLOCK_RE.finditer(full_tex), 1):
        body = match.group(1)
        rows = [r.strip() for r in re.split(r"\\\\", body) if "&" in r]
        if len(rows) < 2:
            continue

        # Identify header row and per-column direction ('max' for ↑/\uparrow, 'min' for ↓/\downarrow)
        header_cells = [c.strip() for c in rows[0].split("&")]
        directions: dict[int, str] = {}
        for col_idx, cell in enumerate(header_cells):
            if "↑" in cell or "\\uparrow" in cell:
                directions[col_idx] = "max"
            elif "↓" in cell or "\\downarrow" in cell:
                directions[col_idx] = "min"
        if not directions:
            continue

        # Collect numeric values per column from data rows (skipping Oracle / Upper Bound rows)
        col_values: dict[int, list[tuple[float, bool, str]]] = {c: [] for c in directions}
        for row in rows[1:]:
            row_clean = re.sub(r"\\(?:toprule|midrule|bottomrule|cmidrule(?:\([^)]*\))?\{[^}]*\}|hline)", "", row).strip()
            if not row_clean or "&" not in row_clean:
                continue
            cells = [c.strip() for c in row_clean.split("&")]
            row_label = cells[0].lower()
            if any(skip in row_label for skip in ("oracle", "upper bound", "human")):
                continue
            for col_idx in directions:
                if col_idx >= len(cells):
                    continue
                cell = cells[col_idx]
                bf_m = TEXTBF_NUM_RE.search(cell)
                if bf_m:
                    col_values[col_idx].append((float(bf_m.group(1)), True, cells[0]))
                else:
                    # Extract leading numeric value (before ± or parenthetical)
                    lead = re.split(r"\\pm|±|\(|\[", cell)[0]
                    num_m = CELL_NUM_RE.search(lead)
                    if num_m:
                        col_values[col_idx].append((float(num_m.group(1)), False, cells[0]))

        for col_idx, entries in col_values.items():
            if len(entries) < 2:
                continue
            bolded = [e for e in entries if e[1]]
            if not bolded:
                continue
            vals = [e[0] for e in entries]
            target = max(vals) if directions[col_idx] == "max" else min(vals)
            for val, _, row_name in bolded:
                if abs(val - target) > 1e-6:
                    arrow = "↑" if directions[col_idx] == "max" else "↓"
                    warnings.append(
                        f"Table #{idx} col {col_idx + 1} ({arrow}) [TABLE_BOLD]: Row '{row_name}' bolds {val}, "
                        f"but column extremum is {target}."
                    )
    return warnings


def run_audit(
    manuscript_path: Path,
    ground_truth_paths: list[Path],
    tolerance: float = 0.15,
    check_tables: bool = True,
) -> dict[str, Any]:
    raw = manuscript_path.read_text(encoding="utf-8", errors="ignore")
    is_tex = manuscript_path.suffix.lower() == ".tex"
    lines = strip_tex_comments(raw) if is_tex else raw.splitlines()
    full_clean = "\n".join(lines)

    warnings: list[str] = []
    warnings.extend(audit_overclaiming(lines))

    checked_numbers = 0
    matched_numbers = 0
    if ground_truth_paths:
        ref_nums = load_ground_truth_numbers(ground_truth_paths)
        num_warns, checked_numbers, matched_numbers = audit_prose_numbers(lines, ref_nums, tolerance, is_tex)
        warnings.extend(num_warns)

    if is_tex and check_tables:
        warnings.extend(audit_latex_table_bolding(full_clean))

    return {
        "manuscript": str(manuscript_path),
        "ground_truth_files": [str(p) for p in ground_truth_paths],
        "checked_numeric_claims": checked_numbers,
        "matched_numeric_claims": matched_numbers,
        "warning_count": len(warnings),
        "warnings": warnings,
    }


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        gt_json = tmp_dir / "results.json"
        gt_json.write_text(
            json.dumps({"qwen4b": {"acc": 0.852, "delta_pp": 55.0, "tok_save_pct": 79.2}}),
            encoding="utf-8",
        )

        # Buggy draft: mismatched number (88.9%), overclaim, wrong bolding in table
        buggy = tmp_dir / "buggy.tex"
        buggy.write_text(
            "Our approach completely eliminates loops and proves that our method outperforms all existing baselines.\n"
            "On Qwen-4B, accuracy reaches 88.9\\% (+55.0 pp) with 79.2\\% token savings.\n"
            "\\begin{tabular}{lr}\n"
            "\\toprule\n"
            "Method & Acc ($\\uparrow$) \\\\\n"
            "\\midrule\n"
            "Baseline & 86.1 \\\\\n"
            "Ours & \\textbf{85.2} \\\\\n"
            "\\bottomrule\n"
            "\\end{tabular}\n",
            encoding="utf-8",
        )
        buggy_rep = run_audit(buggy, [gt_json], tolerance=0.15, check_tables=True)
        tags = {t for w in buggy_rep["warnings"] for t in ("[NUMBER_DRIFT]", "[OVERCLAIM]", "[TABLE_BOLD]") if t in w}
        assert tags == {"[NUMBER_DRIFT]", "[OVERCLAIM]", "[TABLE_BOLD]"}, f"Expected all 3 tags, got {buggy_rep}"

        # Clean draft: exact match, calibrated prose, correct bolding (Oracle excluded)
        clean = tmp_dir / "clean.tex"
        clean.write_text(
            "On Qwen-4B, our router reaches 85.2\\% accuracy (+55.0 pp over B1b) while cutting tokens by 79.2\\%.\n"
            "\\begin{tabular}{lr}\n"
            "\\toprule\n"
            "Method & Acc ($\\uparrow$) \\\\\n"
            "\\midrule\n"
            "Baseline & 30.2 \\\\\n"
            "Ours & \\textbf{85.2} \\\\\n"
            "Oracle Upper Bound & 94.2 \\\\\n"
            "\\bottomrule\n"
            "\\end{tabular}\n",
            encoding="utf-8",
        )
        clean_rep = run_audit(clean, [gt_json], tolerance=0.15, check_tables=True)
        assert clean_rep["warning_count"] == 0, f"Unexpected warnings on clean draft: {clean_rep}"
        assert clean_rep["checked_numeric_claims"] == 3 and clean_rep["matched_numeric_claims"] == 3

    print(
        f"[OK] audit_claims_and_numbers.py self-test passed "
        f"(caught {buggy_rep['warning_count']} drift/overclaim/bolding hazards; 0 false positives on clean draft)."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit claims, numeric drift, and table bolding in a manuscript.")
    parser.add_argument("--manuscript", default=None, help="Path to .tex or .md manuscript.")
    parser.add_argument(
        "--ground-truth",
        action="append",
        default=[],
        help="Path to ground-truth .json, .csv, .md, or .tex results file (repeatable).",
    )
    parser.add_argument("--tolerance", type=float, default=0.15, help="Numeric match tolerance (default: 0.15).")
    parser.add_argument("--check-tables", action="store_true", help="Also verify LaTeX \\textbf{} column extrema.")
    parser.add_argument("--json-out", default=None, help="Optional JSON output report path.")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if any warnings are detected.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in recall and precision self-tests.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.manuscript:
        parser.error("--manuscript is required unless --self-test is set.")

    ms_path = Path(args.manuscript).resolve()
    if not ms_path.exists():
        print(f"[FAIL] Manuscript not found: {ms_path}")
        return 1

    gt_paths: list[Path] = []
    for gt in args.ground_truth:
        p = Path(gt).resolve()
        if not p.exists():
            print(f"[FAIL] Ground-truth file not found: {p}")
            return 1
        gt_paths.append(p)

    report = run_audit(ms_path, gt_paths, tolerance=args.tolerance, check_tables=args.check_tables)

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"=== Claims & Numbers Audit: {ms_path.name} ===")
    if gt_paths:
        print(
            f"Numeric claims matched: {report['matched_numeric_claims']}/{report['checked_numeric_claims']} "
            f"(tolerance=±{args.tolerance})"
        )
    if not report["warnings"]:
        print("[OK] Zero numeric drift, table-bolding, or overclaiming warnings detected.")
        return 0

    print(f"Found {report['warning_count']} item(s) to review:")
    for w in report["warnings"][:40]:
        print(f"  - {w}")
    return 1 if args.strict else 0


if __name__ == "__main__":
    sys.exit(main())
