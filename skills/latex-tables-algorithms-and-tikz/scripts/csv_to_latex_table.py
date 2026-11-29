#!/usr/bin/env python3
"""Convert a results CSV into a publication-ready LaTeX `booktabs` table (bold best, underline 2nd)."""

import argparse
import csv
import sys
from pathlib import Path


def escape_tex(text: str) -> str:
    return (
        text.replace("\\", "\\textbackslash{}")
        .replace("&", "\\&")
        .replace("%", "\\%")
        .replace("_", "\\_")
        .replace("#", "\\#")
    )


def parse_metric_specs(spec: str) -> list[tuple[str, str]]:
    out = []
    for item in spec.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" in item:
            col, direction = item.split(":", 1)
            out.append((col.strip(), direction.strip().lower()))
        else:
            out.append((item, "max"))
    return out


def parse_leading_float(cell: str) -> float | None:
    """Extract leading numeric value from cells like '43.43 ± 0.16' or '0.017'."""
    token = cell.strip().replace("**", "").split()[0] if cell.strip() else ""
    token = token.rstrip("%†*")
    try:
        return float(token)
    except ValueError:
        return None


def render_table(
    rows: list[dict],
    label_col: str,
    metric_specs: list[tuple[str, str]],
    caption: str,
    label: str,
    wide: bool,
    resize: bool,
) -> str:
    best_idx: dict[str, set[int]] = {}
    second_idx: dict[str, set[int]] = {}

    for col, direction in metric_specs:
        scored = []
        for i, r in enumerate(rows):
            v = parse_leading_float(str(r.get(col, "")))
            if v is not None:
                scored.append((v if direction == "max" else -v, i))
        if not scored:
            continue
        uniq_vals = sorted({s[0] for s in scored}, reverse=True)
        top_v = uniq_vals[0]
        best_idx[col] = {i for sv, i in scored if abs(sv - top_v) < 1e-12}
        if len(uniq_vals) > 1:
            sec_v = uniq_vals[1]
            second_idx[col] = {i for sv, i in scored if abs(sv - sec_v) < 1e-12}
        else:
            second_idx[col] = set()

    env = "table*" if wide else "table"
    col_spec = "l" + "c" * len(metric_specs)
    header_cells = [escape_tex(label_col)] + [
        f"{escape_tex(c)} ($\\{'uparrow' if d == 'max' else 'downarrow'}$)"
        for c, d in metric_specs
    ]

    lines = [
        f"\\begin{{{env}}}[t]",
        "  \\centering",
        f"  \\caption{{{caption}}}",
        f"  \\label{{{label}}}",
    ]
    if resize:
        lines.append("  \\resizebox{\\linewidth}{!}{%")
    lines.extend([
        f"  \\begin{{tabular}}{{@{{}}{col_spec}@{{}}}}",
        "    \\toprule",
        "    " + " & ".join(header_cells) + " \\\\",
        "    \\midrule",
    ])

    for i, r in enumerate(rows):
        cells = [escape_tex(str(r.get(label_col, "")))]
        for col, _ in metric_specs:
            raw = str(r.get(col, "—")).strip().replace("±", "\\pm")
            formatted = f"${raw}$" if ("\\pm" in raw or parse_leading_float(raw) is not None) else escape_tex(raw)
            if i in best_idx.get(col, set()):
                formatted = f"\\textbf{{{formatted}}}"
            elif i in second_idx.get(col, set()):
                formatted = f"\\underline{{{formatted}}}"
            cells.append(formatted)
        lines.append("    " + " & ".join(cells) + " \\\\")

    lines.extend([
        "    \\bottomrule",
        "  \\end{tabular}",
    ])
    if resize:
        lines.append("  }")
    lines.append(f"\\end{{{env}}}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert CSV results to publication-ready booktabs LaTeX.")
    parser.add_argument("--input", help="Input CSV path.")
    parser.add_argument("--label-col", default="Method", help="Row label column name.")
    parser.add_argument("--metrics", help="Comma-separated metrics with :max or :min, e.g. 'Acc:max,Loss:min'.")
    parser.add_argument("--caption", default="Experimental comparison. Best results in \\textbf{bold}, second-best \\underline{underlined}.")
    parser.add_argument("--label", default="tab:results")
    parser.add_argument("--wide", action="store_true", help="Emit two-column `table*`.")
    parser.add_argument("--resize", action="store_true", help="Wrap tabular in `\\resizebox{\\linewidth}{!}{...}`.")
    parser.add_argument("--out", default=None, help="Optional output .tex file path.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in LaTeX table generator self-test.")
    args = parser.parse_args()

    if args.self_test:
        sample_rows = [
            {"Method": "Baseline_A", "Acc": "81.2 ± 0.4", "Latency_ms": "14.2"},
            {"Method": "Baseline_B", "Acc": "84.5 ± 0.3", "Latency_ms": "9.8"},
            {"Method": "Ours", "Acc": "88.9 ± 0.2", "Latency_ms": "10.1"},
        ]
        tex = render_table(
            sample_rows,
            "Method",
            [("Acc", "max"), ("Latency_ms", "min")],
            "Benchmark comparison.",
            "tab:demo",
            wide=False,
            resize=False,
        )
        assert "\\textbf{$88.9 \\pm 0.2$}" in tex and "\\textbf{$9.8$}" in tex and "\\underline{$10.1$}" in tex
        print("[OK] CSV-to-LaTeX booktabs self-test passed.")
        return 0

    if not args.input:
        parser.error("Provide --input <results.csv> or --self-test.")

    path = Path(args.input).resolve()
    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = list(reader.fieldnames or [])

    if args.metrics:
        metric_specs = parse_metric_specs(args.metrics)
    else:
        metric_specs = [(c, "max") for c in fieldnames if c != args.label_col]

    tex = render_table(rows, args.label_col, metric_specs, args.caption, args.label, args.wide, args.resize)
    if args.out:
        out_p = Path(args.out).resolve()
        out_p.write_text(tex + "\n", encoding="utf-8")
        print(f"[OK] Wrote LaTeX table to {out_p}")
    else:
        print(tex)
    return 0


if __name__ == "__main__":
    sys.exit(main())
