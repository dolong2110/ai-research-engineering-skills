#!/usr/bin/env python3
"""Audit resumes (.tex, .md, .txt) for ATS compatibility, bullet quantification, clichés, and JD keyword match."""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
import tempfile
from collections import Counter
from typing import Dict, List, Optional, Sequence, Set, Tuple

WEAK_OPENERS_RE = re.compile(
    r"^(?:responsible for|worked on|helped(?: with| to)?|assisted(?: with| in)?|tasked with|participated in|involved in|duties included)\b",
    re.IGNORECASE,
)

CLICHE_PATTERNS = [
    r"\bsynerg(?:y|istic)\b",
    r"\bresults[- ]driven\b",
    r"\bdetail[- ]oriented\b",
    r"\bteam player\b",
    r"\bself[- ]starter\b",
    r"\bgo[- ]getter\b",
    r"\bhard[- ]working\b",
    r"\brockstar\b",
    r"\bninja\b",
    r"\bguru\b",
    r"\bpassionate about\b",
    r"\bseasoned professional\b",
    r"\bdelve(?:s|d|ing)?\b",
    r"\btapestry\b",
    r"\bgroundbreaking\b",
]

FIRST_PERSON_RE = re.compile(r"\b(?:I|my|me|mine|we|our|ours)\b")
METRIC_RE = re.compile(
    r"(?:\b\d+(?:\.\d+)?\s*(?:%|x|×|ms|us|µs|ns|s|sec|min|hr|hrs|k|m|b|kb|mb|gb|tb|gib|bps|qps|rps|tok/s|fps)\b"
    r"|\$\s*\d+(?:[.,]\d+)?[kmb]?"
    r"|\b\d+(?:,\d{3})+\b"
    r"|\b\d+(?:\.\d+)?\s*(?:million|billion|thousand|percent|fold|gpus?|nodes?|users?|papers?|models?|datasets?|queries|requests)\b)",
    re.IGNORECASE,
)
PLACEHOLDER_RE = re.compile(r"\b(?:TODO|TBD|FIXME|XXX|LOREM IPSUM)\b|\[METRIC[^\]]*\]", re.IGNORECASE)

STOPWORDS: Set[str] = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "will", "have",
    "has", "had", "our", "your", "you", "their", "they", "into", "about", "over", "under", "more",
    "most", "such", "than", "then", "also", "other", "well", "using", "used", "work", "working",
    "experience", "years", "strong", "ability", "skills", "team", "teams", "role", "position",
    "company", "including", "across", "within", "through", "between", "based", "build", "building",
    "develop", "developing", "design", "designing", "requirements", "qualifications", "preferred",
    "required", "plus", "minimum", "degree", "bachelor", "master", "phd", "computer", "science",
    "engineering", "related", "field", "equivalent", "must", "should", "can", "may", "not", "all",
    "any", "both", "each", "high", "large", "new", "make", "help", "join", "seeking", "looking",
    "who", "what", "when", "where", "how", "why", "while", "during", "after", "before", "per",
    "etc", "able", "good", "great", "best", "proven", "excellent", "communication", "written",
    "verbal", "collaborate", "collaboration", "fast", "paced", "environment", "equal", "opportunity",
    "employer", "benefits", "salary", "range", "location", "hybrid", "remote", "full", "time",
}


def strip_latex_to_text(raw: str) -> str:
    """Convert LaTeX resume source to approximate plain text while preserving bullets."""
    # Remove comments
    text = re.sub(r"(?<!\\)%[^\n]*", "", raw)
    # Remove preamble before \begin{document} if present
    doc_m = re.search(r"\\begin\{document\}(.*)\\end\{document\}", text, re.DOTALL)
    if doc_m:
        text = doc_m.group(1)
    # Normalize \resumeItem{...} or \item to markdown bullets
    text = re.sub(r"\\resumeItem\{([^}]*)\}", r"\n- \1", text)
    text = re.sub(r"\\item\b\s*", "\n- ", text)
    # Unwrap common formatting commands iteratively
    for _ in range(4):
        text = re.sub(r"\\(?:textbf|textit|emph|underline|textsc|texttt|href\{[^}]*\})\{([^{}]*)\}", r"\1", text)
    # Strip remaining commands
    text = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", " ", text)
    text = text.replace("{", " ").replace("}", " ").replace("~", " ").replace("\\\\", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    return text


def extract_bullets(plain_text: str) -> List[str]:
    bullets: List[str] = []
    for line in plain_text.splitlines():
        s = line.strip()
        m = re.match(r"^(?:[-*•▪◦])\s+(.+)$", s)
        if m:
            content = m.group(1).strip()
            if len(content.split()) >= 4:
                bullets.append(content)
    return bullets


def extract_tech_tokens(text: str) -> Counter[str]:
    # Capture tokens like c++, c#, node.js, ci/cd, pytorch, f1, a/b, sql
    raw_tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9+#./-]{1,28}", text.lower())
    counts: Counter[str] = Counter()
    for tok in raw_tokens:
        clean = tok.strip(".,;:/-")
        if len(clean) < 2 or clean in STOPWORDS:
            continue
        if clean.isdigit():
            continue
        counts[clean] += 1
    return counts


def audit_resume(
    raw_text: str,
    is_tex: bool = False,
    jd_text: Optional[str] = None,
    target_pages: int = 1,
) -> Dict[str, object]:
    """Audit resume text and return structured ATS, bullet, and JD-match diagnostics."""
    ats_warnings: List[str] = []
    if is_tex:
        if "pdfgentounicode" not in raw_text:
            ats_warnings.append("Missing `\\pdfgentounicode=1` (add `\\input{glyphtounicode}` + `\\pdfgentounicode=1` for clean ATS text extraction).")
        if re.search(r"\\usepackage(?:\[[^\]]*\])?\{multicol\}", raw_text) or "\\begin{multicols}" in raw_text:
            ats_warnings.append("Multi-column LaTeX layout (`multicol`) can scramble reading order in legacy ATS parsers.")
        if "\\includegraphics" in raw_text:
            ats_warnings.append("Found `\\includegraphics` — avoid headshots or icon graphics in ATS-targeted resumes.")

    plain = strip_latex_to_text(raw_text) if is_tex else raw_text
    words = re.findall(r"\b\w+\b", plain)
    word_count = len(words)
    bullets = extract_bullets(plain)

    quantified = 0
    weak_bullets: List[str] = []
    long_bullets: List[str] = []
    first_person_bullets: List[str] = []

    for b in bullets:
        if METRIC_RE.search(b):
            quantified += 1
        if WEAK_OPENERS_RE.search(b):
            weak_bullets.append(b[:80])
        if len(b.split()) > 32:
            long_bullets.append(f"({len(b.split())} words) {b[:70]}...")
        if FIRST_PERSON_RE.search(b):
            first_person_bullets.append(b[:80])

    cliches_found: List[str] = []
    for pat in CLICHE_PATTERNS:
        for m in re.finditer(pat, plain, re.IGNORECASE):
            cliches_found.append(m.group(0))

    placeholders = [m.group(0) for m in PLACEHOLDER_RE.finditer(plain)]

    min_words = 350 * target_pages
    max_words = 700 * target_pages
    length_status = "ok"
    if word_count < min_words:
        length_status = "too_short"
    elif word_count > max_words:
        length_status = "too_long"

    jd_report: Optional[Dict[str, object]] = None
    if jd_text:
        res_toks = set(extract_tech_tokens(plain).keys())
        jd_counts = extract_tech_tokens(jd_text)
        top_jd = [tok for tok, _ in jd_counts.most_common(40)]
        matched = [t for t in top_jd if t in res_toks]
        missing = [t for t in top_jd if t not in res_toks]
        cov = (len(matched) / len(top_jd)) if top_jd else 1.0
        jd_report = {
            "top_jd_terms": len(top_jd),
            "matched_count": len(matched),
            "coverage": cov,
            "matched": matched[:20],
            "missing": missing[:20],
        }

    return {
        "word_count": word_count,
        "length_status": length_status,
        "bullet_count": len(bullets),
        "quantified_bullets": quantified,
        "quantified_ratio": (quantified / len(bullets)) if bullets else 0.0,
        "weak_bullets": weak_bullets,
        "long_bullets": long_bullets,
        "first_person_bullets": first_person_bullets,
        "cliches": sorted(set(c.lower() for c in cliches_found)),
        "placeholders": placeholders,
        "ats_warnings": ats_warnings,
        "jd_report": jd_report,
    }


def run_self_test() -> int:
    sample_resume = """
    # Alex Rivera
    ## Experience
    - Engineered a distributed PyTorch FSDP training pipeline on 32 GPUs, cutting epoch latency by 42% and saving $18K/month.
    - Built a C++20 low-latency order book parser achieving 850 ns p99 latency across 1.2M messages/sec.
    - Responsible for helping my team with synergistic dashboard updates.
    - Architected a RAG evaluation suite across 5,000 queries, raising recall@5 from 71.2% to 88.4% with zero latency regression.
    """
    sample_jd = """
    We are hiring an ML Systems Engineer to build PyTorch FSDP distributed training,
    Triton CUDA kernels, C++20 low-latency inference, and RAG evaluation benchmarks on Kubernetes.
    """
    rep = audit_resume(sample_resume, is_tex=False, jd_text=sample_jd, target_pages=1)
    assert rep["bullet_count"] == 4
    assert rep["quantified_bullets"] == 3
    assert len(rep["weak_bullets"]) == 1
    assert len(rep["first_person_bullets"]) == 1
    assert "synergistic" in rep["cliches"]
    jd = rep["jd_report"]
    assert jd is not None and "pytorch" in jd["matched"] and "kubernetes" in jd["missing"]

    with tempfile.TemporaryDirectory() as tmp:
        tex_p = pathlib.Path(tmp) / "cv.tex"
        tex_p.write_text(
            "\\documentclass{article}\\usepackage{multicol}\\begin{document}\\begin{itemize}"
            "\\item Reduced p99 latency by 35\\% via Rust caching.\\end{itemize}\\end{document}",
            encoding="utf-8",
        )
        tex_rep = audit_resume(tex_p.read_text(encoding="utf-8"), is_tex=True)
        assert len(tex_rep["ats_warnings"]) == 2

    print("[OK] audit_resume_ats.py self-test passed (XYZ metrics + cliché/weak-verb + ATS LaTeX + JD keyword match).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit resumes (.tex/.md/.txt) for ATS hygiene, impact metrics, and JD fit.")
    parser.add_argument("--resume", default=None, help="Path to resume (.tex, .md, or .txt).")
    parser.add_argument("--jd", default=None, help="Optional Job Description text/markdown file.")
    parser.add_argument("--target-pages", type=int, default=1, help="Target page count (1 for industry, 2+ for senior/CV).")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification tests.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.resume:
        parser.error("--resume is required unless --self-test is set.")

    res_path = pathlib.Path(args.resume).resolve()
    if not res_path.exists():
        print(f"[FAIL] Resume file not found: {res_path}")
        return 1

    jd_text = pathlib.Path(args.jd).read_text(encoding="utf-8", errors="ignore") if args.jd else None
    rep = audit_resume(
        res_path.read_text(encoding="utf-8", errors="ignore"),
        is_tex=(res_path.suffix.lower() == ".tex"),
        jd_text=jd_text,
        target_pages=args.target_pages,
    )

    print(f"=== Resume & ATS Audit: {res_path.name} (target={args.target_pages} page(s)) ===")
    print(f"Word Count         : {rep['word_count']} ({rep['length_status']})")
    q_pct = float(rep["quantified_ratio"]) * 100.0
    print(f"Bullet Metrics     : {rep['quantified_bullets']}/{rep['bullet_count']} bullets quantified ({q_pct:.1f}%; target >= 70%)")
    if rep["ats_warnings"]:
        for w in rep["ats_warnings"]:
            print(f"  [WARN] [ATS] {w}")
    if rep["weak_bullets"]:
        print(f"  [WARN] Weak opener(s) ({len(rep['weak_bullets'])}): {rep['weak_bullets'][:3]}")
    if rep["first_person_bullets"]:
        print(f"  [WARN] First-person pronoun(s) in {len(rep['first_person_bullets'])} bullet(s) — drop I/my/we.")
    if rep["long_bullets"]:
        print(f"  [WARN] Overlong bullet(s) (>32 words): {rep['long_bullets'][:3]}")
    if rep["cliches"]:
        print(f"  [WARN] Clichés/buzzwords found: {', '.join(rep['cliches'])}")
    if rep["placeholders"]:
        print(f"  [FAIL] Unresolved placeholders remaining: {', '.join(rep['placeholders'])}")

    jd_rep = rep["jd_report"]
    if isinstance(jd_rep, dict):
        print(
            f"\n=== JD Keyword Alignment ({jd_rep['matched_count']}/{jd_rep['top_jd_terms']} top terms = {float(jd_rep['coverage']) * 100:.1f}%) ==="
        )
        print(f"  Matched : {', '.join(jd_rep['matched'])}")
        print(f"  Missing : {', '.join(jd_rep['missing'])}")
        print("  (Only add missing keywords if you have genuine, verifiable experience with them.)")

    return 1 if rep["placeholders"] else 0


if __name__ == "__main__":
    sys.exit(main())
