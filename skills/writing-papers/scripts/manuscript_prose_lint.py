#!/usr/bin/env python3
"""Lint academic .tex or .md manuscripts for AI-slop clichés, rigor hazards,
undefined acronyms, abstract hygiene, notation bugs, and LaTeX micro-typography.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

BANNED_BUZZWORDS = [
    r"\bdelve(?:s|d|ing)?\b",
    r"\btapestry\b",
    r"\btestament\b",
    r"\bpivotal\b",
    r"\bgroundbreaking\b",
    r"\bparadigm\s+shift\b",
    r"\brealm\b",
    r"\bfoster(?:s|ed|ing)?\b",
    r"\bunderscore(?:s|d|ing)?\b",
    r"\bintricate\b",
    r"\bmeticulous(?:ly)?\b",
    r"\brevolutioniz(?:e|es|ed|ing)\b",
    r"\bgame[- ]chang(?:er|ing)\b",
    r"\bunprecedented\b",
]

THROAT_CLEARING_PATTERNS = [
    (
        r"\bin\s+recent\s+years,\s+[^.]{0,80}(?:witnessed|seen|experienced)\s+(?:remarkable|rapid|tremendous|unprecedented)",
        "Generic throat-clearing opening ('In recent years, ... witnessed remarkable...') — start directly with the task and concrete bottleneck.",
    ),
    (
        r"\bas\s+can\s+be\s+(?:clearly\s+)?seen\s+(?:in|from)\s+(?:Table|Figure|Fig\.|Tab\.)",
        "Weak table/figure narration ('As can be clearly seen in...') — lead with the analytical takeaway and cite (\\cref{...}).",
    ),
    (
        r"\bit\s+is\s+(?:worth\s+noting|interesting\s+to\s+note|easy\s+to\s+see)\s+that\b",
        "Filler lead-in ('It is worth noting / easy to see that') — cut filler and state the finding or derivation directly.",
    ),
    (
        r"\b(?:obviously|trivially)\b",
        "Avoid dismissive qualifiers ('obviously'/'trivially') — state the 1-line derivation or cite the lemma.",
    ),
    (
        r"\b(?:huge|dramatic|massive)\s+(?:margin|gain|improvement|boost)\b",
        "Unquantified hype qualifier ('huge/dramatic margin') — replace with exact numeric deltas and uncertainty.",
    ),
]

PLACEHOLDER_PATTERNS = [
    r"\b(?:TODO|FIXME|TBD|XXX)\b",
    r"\[(?:cite|citation\s+needed|ref|insert\s+[^\]]+)\]",
]

ITALIC_MATH_FUNCS_RE = re.compile(
    r"(?<!\\)\$[^$]*(?<![\\a-zA-Z])(?:softmax|sigmoid|relu|gelu|argmin|argmax|LayerNorm|CrossAttn|Concat)\s*\([^$]*\$"
)
LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
REF_RE = re.compile(r"\\(?:ref|cref|Cref|eqref|autoref)\{([^}]+)\}")
ABSTRACT_BLOCK_RE = re.compile(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", re.DOTALL)
TABULAR_SPEC_RE = re.compile(r"\\begin\{tabular\*?\}(?:\{[^}]*\})?\{([^}]*)\}")
UNESCAPED_SPACE_CITE_RE = re.compile(r"[A-Za-z0-9]\s+\\(?:cite|citep|citet|ref|eqref)\{")
STRAIGHT_QUOTES_RE = re.compile(r'(?<![=\\])"[^"\n]{1,80}"')
NEGATIVE_VSPACE_RE = re.compile(r"\\vspace\*?\{\s*-\s*(\d+(?:\.\d+)?)\s*(pt|mm|cm|em|ex|in)\s*\}")
ACRONYM_TOKEN_RE = re.compile(r"\b([A-Z]{3,6})\b")

# Widely accepted standard acronyms, venues, activations, and vendor names that do not require expansion.
STANDARD_ACRONYMS = frozenset({
    "AAAI", "ACL", "ACM", "AISTATS", "API", "ASCII", "AST", "AUC", "AUROC",
    "AVX", "AWQ", "BERT", "BF16", "BLEU", "CNN", "COLT", "COT", "CPU", "CSS",
    "CSV", "CUDA", "CVPR", "DDP", "DNA", "DPO", "ECCV", "ECE", "EMA", "EMNLP",
    "EOS", "FAQ", "FID", "FLOP", "FLOPS", "FOCS", "FP16", "FP32", "FP64", "FP8",
    "FSDP", "GELU", "GNN", "GPT", "GPTQ", "GPU", "GPUS", "GQA", "GRPO", "GSM",
    "HTML", "HTTP", "HTTPS", "ICCV", "ICLR", "ICML", "IEEE", "INT4", "INT8",
    "IQR", "JMLR", "JSON", "JSONL", "KDD", "KL", "KPI", "LLM", "LLMS", "LORA",
    "MAE", "MAP", "MATH", "MDP", "MHA", "MIT", "MLP", "MMLU", "MOE", "MPI",
    "MSE", "NA", "NAACL", "NCCL", "NLP", "NSDI", "NVIDIA", "OCR", "ONNX", "OOD",
    "OOM", "OSDI", "PAC", "PCA", "PDF", "PNAS", "POSIX", "PPO", "QLORA", "RAG",
    "RAM", "RELU", "RGB", "RLHF", "RMSE", "RNA", "RNN", "ROC", "ROUGE", "SEM",
    "SFT", "SGD", "SHA", "SIGMOD", "SIMD", "SLA", "SLI", "SLO", "SNR", "SODA",
    "SOSP", "SOTA", "SQL", "SSM", "STD", "STOC", "SVD", "SVG", "TMLR", "TOML",
    "TPAMI", "TPOT", "TPU", "TTFT", "UAI", "UCB", "UID", "URL", "USA", "UTF",
    "UUID", "VAE", "VLDB", "VLLM", "VLM", "VLMS", "VRAM", "WWW", "XML", "YAML",
    # Common Roman numerals / figure labels
    "III", "VII", "VIII", "XII",
})


def strip_tex_comments(text: str) -> list[str]:
    """Strip unescaped LaTeX `%` comments line by line while preserving line numbers."""
    return [re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines()]


def extract_body_lines(lines: list[str], is_tex: bool) -> list[tuple[int, str]]:
    """Return (1-based lineno, line) pairs restricted to document body for .tex files."""
    if not is_tex:
        return list(enumerate(lines, 1))
    in_body = any("\\begin{document}" in line for line in lines)
    if not in_body:
        return list(enumerate(lines, 1))
    result: list[tuple[int, str]] = []
    started = False
    for lineno, line in enumerate(lines, 1):
        if "\\begin{document}" in line:
            started = True
            continue
        if "\\end{document}" in line:
            break
        if started:
            result.append((lineno, line))
    return result


def strip_latex_markup_for_prose(text: str) -> str:
    """Remove LaTeX commands, math expressions, and code spans before prose-level scans."""
    cleaned = re.sub(r"\\(?:cite|citep|citet|ref|cref|Cref|eqref|label|url|href|includegraphics|input|bibliography|bibliographystyle|texttt|code)\*?(?:\[[^\]]*\])?\{[^}]*\}", " ", text)
    cleaned = re.sub(r"\$\$.*?\$\$", " ", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"(?<!\\)\$[^$\n]+\$", " ", cleaned)
    cleaned = re.sub(r"`[^`]+`", " ", cleaned)
    cleaned = re.sub(r"\\[a-zA-Z]+\*?", " ", cleaned)
    return cleaned


def find_undefined_acronyms(body_lines: list[tuple[int, str]], is_tex: bool) -> list[str]:
    """Detect ALL-CAPS acronyms (3-6 letters) used in prose without an explicit definition."""
    warnings: list[str] = []
    in_ignored_env = False
    ignored_envs = {"equation", "equation*", "align", "align*", "gather", "gather*", "verbatim", "lstlisting", "minted", "tikzpicture", "tabular", "tabular*"}

    defined: set[str] = set(STANDARD_ACRONYMS)
    first_seen_undefined: dict[str, int] = {}

    for lineno, raw_line in body_lines:
        if is_tex:
            begin_m = re.search(r"\\begin\{([^}]+)\}", raw_line)
            if begin_m and begin_m.group(1) in ignored_envs:
                in_ignored_env = True
                continue
            end_m = re.search(r"\\end\{([^}]+)\}", raw_line)
            if end_m and end_m.group(1) in ignored_envs:
                in_ignored_env = False
                continue
            if in_ignored_env:
                continue
            # Ignore section headings and captions for first-use counting? Keep captions/sections for definitions.
            prose = strip_latex_markup_for_prose(raw_line)
        else:
            if raw_line.strip().startswith("```") or raw_line.strip().startswith("|"):
                continue
            prose = re.sub(r"`[^`]+`", " ", raw_line)

        # Detect definitions: "(ACR)" or "ACR (" or "ACR:"
        for m in re.finditer(r"\(([A-Z]{3,6})\)|\b([A-Z]{3,6})\s*\(|\b([A-Z]{3,6})\s*:", prose):
            acr = m.group(1) or m.group(2) or m.group(3)
            if acr:
                defined.add(acr)

        # Skip pure uppercase headings/lines (e.g. "ABSTRACT" or "TABLE I")
        letters = [c for c in prose if c.isalpha()]
        if letters and sum(c.isupper() for c in letters) / len(letters) > 0.65:
            continue

        for m in ACRONYM_TOKEN_RE.finditer(prose):
            token = m.group(1)
            if token not in defined and token not in first_seen_undefined:
                first_seen_undefined[token] = lineno

    for acr, lineno in sorted(first_seen_undefined.items(), key=lambda kv: kv[1]):
        if acr not in defined:
            warnings.append(
                f"L{lineno} [CLARITY] Acronym '{acr}' appears without prior expansion (define as 'Full Name ({acr})' on first use)."
            )
    return warnings


def lint_manuscript(path: Path, single_file: bool = False) -> list[str]:
    """Lint a .tex or .md manuscript and return structured warning strings."""
    raw = path.read_text(encoding="utf-8", errors="ignore")
    is_tex = path.suffix.lower() == ".tex"
    lines = strip_tex_comments(raw) if is_tex else raw.splitlines()
    body_lines = extract_body_lines(lines, is_tex)
    clean_full = "\n".join(line for _, line in body_lines)

    warnings: list[str] = []

    # 1. Buzzword / AI-ism, throat-clearing, and placeholder scans
    for lineno, line in body_lines:
        prose_line = strip_latex_markup_for_prose(line) if is_tex else line
        for pat in BANNED_BUZZWORDS:
            m = re.search(pat, prose_line, re.IGNORECASE)
            if m:
                warnings.append(f"L{lineno} [STYLE] Avoid LLM buzzword '{m.group(0)}': {line.strip()[:90]}")

        for pat, msg in THROAT_CLEARING_PATTERNS:
            if re.search(pat, prose_line, re.IGNORECASE):
                warnings.append(f"L{lineno} [STYLE] {msg}")

        for pat in PLACEHOLDER_PATTERNS:
            m = re.search(pat, prose_line)
            if m:
                warnings.append(f"L{lineno} [DRAFT] Unresolved draft placeholder '{m.group(0)}': {line.strip()[:80]}")

    # 2. Overuse of 'novel' and 'leverage'
    prose_full = strip_latex_markup_for_prose(clean_full) if is_tex else clean_full
    novel_hits = len(re.findall(r"\bnovel\b", prose_full, re.IGNORECASE))
    if novel_hits > 2:
        warnings.append(
            f"[STYLE] Word 'novel' appears {novel_hits} times (prefer <= 2; demonstrate novelty via concrete deltas)."
        )

    leverage_hits = len(re.findall(r"\bleverag(?:e|es|ed|ing)\b", prose_full, re.IGNORECASE))
    if leverage_hits > 3:
        warnings.append(
            f"[STYLE] Word 'leverage' appears {leverage_hits} times (prefer concrete verbs: 'use', 'exploit', 'apply')."
        )

    # 3. Unquantified 'significantly' check (requires nearby p-value, CI, %, pp, or statistical qualifier)
    sig_hits = [
        lineno
        for lineno, line in body_lines
        if re.search(r"\bsignificantly\b", line, re.IGNORECASE)
        and not re.search(
            r"(?:p\s*[<≤=]|statistically|\d+\.?\d*\s*(?:\\?%|pp\b|×|\\times)|95\s*\\?%\s*CI|bootstrap|holm|wilcoxon|mcnemar|t-test)",
            line,
            re.IGNORECASE,
        )
    ]
    if sig_hits:
        warnings.append(
            f"[RIGOR] 'significantly' used without statistical test or numeric delta on line(s) {sig_hits[:6]} (prefer 'substantially' unless reporting a test)."
        )

    # 4. Undefined acronyms
    warnings.extend(find_undefined_acronyms(body_lines, is_tex))

    if is_tex:
        full_tex = "\n".join(lines)

        # 5. Abstract checks: \cite, \ref, and word count
        abs_m = ABSTRACT_BLOCK_RE.search(full_tex)
        if abs_m:
            abs_text = abs_m.group(1)
            if re.search(r"\\cite", abs_text):
                warnings.append("[LATEX] Found `\\cite` inside `\\begin{abstract}` — abstracts should be self-contained.")
            if re.search(r"\\(?:ref|cref|Cref|eqref)\{", abs_text):
                warnings.append("[LATEX] Found `\\ref`/`\\cref` inside `\\begin{abstract}` — avoid internal cross-references in abstracts.")
            abs_words = re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", strip_latex_markup_for_prose(abs_text))
            if len(abs_words) > 280:
                warnings.append(f"[STRUCTURE] Abstract is {len(abs_words)} words (target 150--230 words; trim for crispness).")

        # 6. Label & reference hygiene
        defined_labels = set(LABEL_RE.findall(full_tex))
        referenced_labels: set[str] = set()
        for m in REF_RE.finditer(full_tex):
            for key in m.group(1).split(","):
                cleaned_key = key.strip()
                if cleaned_key:
                    referenced_labels.add(cleaned_key)

        unused_labels = sorted(defined_labels - referenced_labels)
        if unused_labels:
            warnings.append(f"[LATEX] Unreferenced `\\label`s ({len(unused_labels)}): {', '.join(unused_labels[:10])}")

        if single_file:
            missing_labels = sorted(referenced_labels - defined_labels)
            if missing_labels:
                warnings.append(f"[LATEX] Referenced label(s) not defined in file ({len(missing_labels)}): {', '.join(missing_labels[:10])}")

        # 7. Typography, tables, math operators, and margin hacking
        neg_vspace_lines: list[int] = []
        for lineno, line in body_lines:
            for tm in TABULAR_SPEC_RE.finditer(line):
                if "|" in tm.group(1):
                    warnings.append(
                        f"L{lineno} [TYPOGRAPHY] Vertical rule `|` in tabular spec `{tm.group(1)}` — prefer `booktabs` without vertical lines."
                    )
            if "\\hline" in line:
                warnings.append(f"L{lineno} [TYPOGRAPHY] Found `\\hline` — prefer `\\toprule`, `\\midrule`, `\\bottomrule`.")
            if ITALIC_MATH_FUNCS_RE.search(line):
                warnings.append(
                    f"L{lineno} [MATH] Multi-letter math operator without `\\operatorname{{...}}`: {line.strip()[:80]}"
                )
            if STRAIGHT_QUOTES_RE.search(line) and not line.lstrip().startswith("\\"):
                warnings.append(f"L{lineno} [TYPOGRAPHY] Straight ASCII quotes `\"...\"` in LaTeX — use `` ``...'' ``.")
            if NEGATIVE_VSPACE_RE.search(line):
                neg_vspace_lines.append(lineno)

        if neg_vspace_lines:
            warnings.append(
                f"[LAYOUT] Negative `\\vspace` detected on {len(neg_vspace_lines)} line(s) (e.g. L{neg_vspace_lines[:5]}) — avoid spacing hacks that risk desk rejection."
            )

        space_cite_lines = [lineno for lineno, line in body_lines if UNESCAPED_SPACE_CITE_RE.search(line)]
        if space_cite_lines:
            warnings.append(
                f"[TYPOGRAPHY] Breakable space before `\\cite`/`\\ref` on {len(space_cite_lines)} line(s) (e.g. L{space_cite_lines[:5]}) — use `~\\cite{{...}}` or `\\cref{{...}}`."
            )

    return warnings


def run_self_test() -> int:
    """Verify both recall (detecting known bugs) and precision (zero false alarms on clean LaTeX)."""
    with tempfile.TemporaryDirectory() as tmp:
        buggy_tex = Path(tmp) / "buggy.tex"
        buggy_tex.write_text(
            "\\begin{document}\n"
            "\\begin{abstract}In recent years, deep learning has witnessed remarkable progress. "
            "We delve into a groundbreaking method \\cite{foo} using \\cref{tab:missing}.\\end{abstract}\n"
            "Our method significantly improves accuracy with $softmax(x)$ using ZXQ routing. TODO finish.\n"
            "It is worth noting that as can be clearly seen in Table 1, gains are \"large\".\n"
            "\\vspace{-8pt}\n"
            "\\begin{tabular}{|l|c|}\\hline A & 1 \\\\ \\end{tabular}\\label{tab:unused}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )
        buggy_warns = lint_manuscript(buggy_tex, single_file=True)
        expected_tags = {"[STYLE]", "[DRAFT]", "[RIGOR]", "[CLARITY]", "[LATEX]", "[TYPOGRAPHY]", "[MATH]", "[LAYOUT]"}
        found_tags = {tag for w in buggy_warns for tag in expected_tags if tag in w}
        missing_tags = expected_tags - found_tags
        assert not missing_tags, f"Missed warning categories {missing_tags}; got {buggy_warns}"

        clean_tex = Path(tmp) / "clean.tex"
        clean_tex.write_text(
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "\\begin{abstract}\n"
            "Constrained decoding often triggers repetitive reasoning loops in small language models. "
            "We introduce Conformal Budget-Aware Routing (CBAR), an inference-time controller calibrated on 60 prompts. "
            "Across 8 models, CBAR cuts tokens by 73\\% while improving macro accuracy by +12.7 pp.\n"
            "\\end{abstract}\n"
            "\\section{Introduction}\\label{sec:intro}\n"
            "As summarized in Table~\\ref{tab:main}, Conformal Budget-Aware Routing (CBAR) outperforms baselines "
            "significantly ($p < 0.001$, paired bootstrap) across all LLM benchmarks. "
            "We compute probabilities via $\\operatorname{softmax}(\\mathbf{z})$ and cite prior work~\\cite{smith2024}. "
            "Our method handles ``strict'' constraints cleanly (Section~\\ref{sec:intro}).\n"
            "\\begin{table}[t]\\label{tab:main}\n"
            "\\begin{tabular}{lr}\\toprule Method & Acc. \\\\ \\midrule CBAR & 85.2 \\\\ \\bottomrule\\end{tabular}\n"
            "\\end{table}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )
        clean_warns = lint_manuscript(clean_tex, single_file=True)
        assert not clean_warns, f"False positive warnings on clean LaTeX: {clean_warns}"

    print(
        f"[OK] manuscript_prose_lint.py self-test passed "
        f"(recall={len(buggy_warns)} hazards across all 8 categories, clean false-positives=0)."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint academic .tex / .md prose, rigor, and LaTeX micro-typography.")
    parser.add_argument("--file", default=None, help="Path to .tex or .md manuscript.")
    parser.add_argument("--single-file", action="store_true", help="Also flag \\ref/\\cref targets missing within this file.")
    parser.add_argument("--json-out", default=None, help="Optional path to write structured JSON lint report.")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 if any warnings are found.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in recall and precision self-tests.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.file:
        parser.error("--file is required unless --self-test is set.")

    path = Path(args.file).resolve()
    if not path.exists():
        print(f"[FAIL] File not found: {path}")
        return 1

    warnings = lint_manuscript(path, single_file=args.single_file)

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps({"file": str(path), "warning_count": len(warnings), "warnings": warnings}, indent=2),
            encoding="utf-8",
        )

    print(f"=== Manuscript Prose & Style Lint: {path.name} ===")
    if not warnings:
        print("[OK] Zero prose, rigor, clarity, or LaTeX typography warnings detected.")
        return 0

    print(f"Found {len(warnings)} item(s) to review:")
    for warning in warnings[:40]:
        print(f"  - {warning}")
    if len(warnings) > 40:
        print(f"  ... and {len(warnings) - 40} additional item(s).")
    return 1 if args.strict else 0


if __name__ == "__main__":
    sys.exit(main())
