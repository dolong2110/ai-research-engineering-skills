#!/usr/bin/env python3
"""Scaffold, convert BibTeX to CV publications, lint ATS/LaTeX hygiene, and compile resumes/CVs."""

from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Dict, List, Optional, Tuple

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
RESOURCES_DIR = SCRIPT_DIR.parent / "resources"


def parse_bib_entries(bib_text: str) -> List[Dict[str, str]]:
    """Parse basic BibTeX entries into dicts (type, key, title, author, venue, year, url)."""
    entries: List[Dict[str, str]] = []
    chunks = re.split(r"(?=@[a-zA-Z]+\s*\{)", bib_text)
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk.startswith("@"):
            continue
        hdr = re.match(r"@([a-zA-Z]+)\s*\{\s*([^,\s]+)\s*,", chunk)
        if not hdr:
            continue
        entry: Dict[str, str] = {"type": hdr.group(1).lower(), "key": hdr.group(2)}
        for field in ("title", "author", "booktitle", "journal", "year", "url", "eprint"):
            m = re.search(rf"\b{field}\s*=\s*(?:\{{((?:[^{{}}]|\{{[^{{}}]*\}})*)\}}|\"([^\"]*)\"|(\d{{4}}))", chunk, re.IGNORECASE)
            if m:
                val = next(v for v in m.groups() if v is not None)
                entry[field] = re.sub(r"\s+", " ", val).strip()
        entries.append(entry)
    entries.sort(key=lambda e: int(e.get("year", "0")) if e.get("year", "0").isdigit() else 0, reverse=True)
    return entries


def format_authors_latex(raw_authors: str, highlight_author: Optional[str] = None) -> str:
    """Format 'Last, First and Last2, First2' into clean 'First Last, First2 Last2' with optional bolding."""
    parts = [p.strip() for p in re.split(r"\s+and\s+", raw_authors) if p.strip()]
    formatted: List[str] = []
    hl = highlight_author.strip().lower() if highlight_author else ""
    for p in parts:
        if "," in p:
            last, first = [x.strip() for x in p.split(",", 1)]
            name = f"{first} {last}".strip()
        else:
            name = p
        if hl and hl in name.lower():
            name = f"\\textbf{{{name}}}"
        formatted.append(name)
    return ", ".join(formatted)


def bib_to_cv_latex(bib_text: str, highlight_author: Optional[str] = None) -> str:
    """Convert BibTeX entries into a LaTeX enumerate block for Academic CVs."""
    entries = parse_bib_entries(bib_text)
    if not entries:
        return "% No BibTeX entries parsed.\n"
    lines = ["\\begin{enumerate}[leftmargin=0.25in, itemsep=3pt]"]
    for e in entries:
        authors = format_authors_latex(e.get("author", "Unknown Author"), highlight_author)
        title = e.get("title", "Untitled").strip("{}")
        venue = e.get("booktitle") or e.get("journal") or ("arXiv preprint" if e.get("eprint") else "Preprint")
        year = e.get("year", "")
        link_str = ""
        if e.get("url"):
            link_str = f" [\\href{{{e['url']}}}{{Link}}]"
        elif e.get("eprint"):
            link_str = f" [\\href{{https://arxiv.org/abs/{e['eprint']}}}{{arXiv}}]"
        lines.append(f"  \\item {authors}. ``{title}.'' In \\textit{{{venue}}}, {year}.{link_str}")
    lines.append("\\end{enumerate}")
    return "\n".join(lines) + "\n"


def lint_resume_tex(tex_text: str) -> Tuple[List[str], List[str]]:
    """Return (errors, warnings) for ATS compatibility, placeholders, and LaTeX syntax hazards."""
    errors: List[str] = []
    warnings: List[str] = []

    stripped = re.sub(r"(?<!\\)%[^\n]*", "", tex_text)
    if "\\begin{document}" not in stripped or "\\end{document}" not in stripped:
        errors.append("Missing `\\begin{document}` or `\\end{document}`.")

    # Brace balance check on non-escaped braces
    opens = len(re.findall(r"(?<!\\)\{", stripped))
    closes = len(re.findall(r"(?<!\\)\}", stripped))
    if opens != closes:
        errors.append(f"Unbalanced curly braces: {opens} `{{` vs {closes} `}}`.")

    if "pdfgentounicode" not in tex_text:
        warnings.append("Missing `\\pdfgentounicode=1` — add `\\input{glyphtounicode}` + `\\pdfgentounicode=1` for clean ATS copy/paste.")
    if "\\begin{multicols}" in stripped or re.search(r"\\usepackage(?:\[[^\]]*\])?\{multicol\}", stripped):
        warnings.append("`multicol` layout detected — single-column templates parse much more reliably in ATS.")
    if "\\includegraphics" in stripped:
        warnings.append("Found `\\includegraphics` — avoid headshots or icon graphics for ATS resumes.")

    # Unescaped ampersand in prose (outside tabular environments is hard to prove perfectly, check obvious "R&D" / "A&B")
    if re.search(r"[A-Za-z]&[A-Za-z]", stripped):
        warnings.append("Found unescaped `&` inside word (e.g., `R&D`) — escape as `\\&` in LaTeX.")

    for pat in (r"YOUR\\?_FULL\\?_NAME", r"\bTODO\b", r"\bTBD\b", r"\[METRIC[^\]]*\]", r"email@example\.com"):
        m = re.search(pat, stripped)
        if m:
            warnings.append(f"Unfilled template placeholder detected: `{m.group(0)}`.")

    return errors, warnings


def cmd_scaffold(args: argparse.Namespace) -> int:
    tpl_name = "industry_resume_template.tex" if args.style == "industry" else "academic_cv_template.tex"
    tpl_path = RESOURCES_DIR / tpl_name
    if not tpl_path.exists():
        print(f"[FAIL] Template missing: {tpl_path}")
        return 1

    content = tpl_path.read_text(encoding="utf-8")
    if args.bib and args.style == "academic":
        bib_text = pathlib.Path(args.bib).read_text(encoding="utf-8")
        pub_block = bib_to_cv_latex(bib_text, highlight_author=args.author)
        replacement = f"% AUTO_PUBLICATIONS_START\n{pub_block}% AUTO_PUBLICATIONS_END"
        content = re.sub(
            r"% AUTO_PUBLICATIONS_START.*?% AUTO_PUBLICATIONS_END",
            lambda _m: replacement,
            content,
            flags=re.DOTALL,
        )

    out_path = pathlib.Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    print(f"[OK] Scaffolded {args.style} LaTeX template -> {out_path}")
    return 0


def cmd_lint(args: argparse.Namespace) -> int:
    path = pathlib.Path(args.tex).resolve()
    if not path.exists():
        print(f"[FAIL] File not found: {path}")
        return 1
    errors, warnings = lint_resume_tex(path.read_text(encoding="utf-8", errors="ignore"))
    print(f"=== LaTeX Resume/CV Lint: {path.name} ===")
    for e in errors:
        print(f"  [FAIL] {e}")
    for w in warnings:
        print(f"  [WARN] {w}")
    if not errors and not warnings:
        print("[OK] Clean LaTeX & ATS hygiene.")
    return 1 if errors else 0


def cmd_build(args: argparse.Namespace) -> int:
    path = pathlib.Path(args.tex).resolve()
    if not path.exists():
        print(f"[FAIL] File not found: {path}")
        return 1
    pdflatex = shutil.which("pdflatex")
    if not pdflatex:
        print("[FAIL] `pdflatex` not found on PATH. Install BasicTeX/TeX Live or run `lint` offline.")
        return 1

    proc = subprocess.run(
        [pdflatex, "-interaction=nonstopmode", "-halt-on-error", path.name],
        cwd=str(path.parent),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if proc.returncode != 0:
        print("[FAIL] pdflatex compilation failed:")
        print(proc.stdout[-1500:])
        return 1

    log_path = path.with_suffix(".log")
    log_text = log_path.read_text(encoding="utf-8", errors="ignore") if log_path.exists() else proc.stdout
    overfull = re.findall(r"Overfull \\[hv]box[^\n]*", log_text)
    pages_m = re.search(r"Output written on .*?\((\d+)\s+pages?", log_text)
    pages = int(pages_m.group(1)) if pages_m else 0

    print(f"[OK] Compiled {path.with_suffix('.pdf').name} ({pages} page(s), {len(overfull)} overfull box warning(s)).")
    if overfull:
        for line in overfull[:5]:
            print(f"  [WARN] {line}")
    if args.max_pages and pages > args.max_pages:
        print(f"[FAIL] Page count ({pages}) exceeds --max-pages={args.max_pages}!")
        return 1

    pdftotext = shutil.which("pdftotext")
    if pdftotext and path.with_suffix(".pdf").exists():
        ext = subprocess.run(
            [pdftotext, str(path.with_suffix(".pdf")), "-"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        extracted_words = len(ext.stdout.split())
        print(f"[OK] ATS text extraction verified via pdftotext ({extracted_words} words extracted).")
    return 0


def run_self_test() -> int:
    sample_bib = """
    @inproceedings{rivera2026neurips,
      title={Fast Learned Caching with Robust Bounds},
      author={Rivera, Alex and Chen, Maya},
      booktitle={Advances in Neural Information Processing Systems (NeurIPS)},
      year={2026},
      eprint={2601.01234}
    }
    """
    cv_block = bib_to_cv_latex(sample_bib, highlight_author="Rivera")
    assert "\\textbf{Alex Rivera}" in cv_block
    assert "NeurIPS" in cv_block and "2601.01234" in cv_block

    with tempfile.TemporaryDirectory() as tmp:
        ind_path = pathlib.Path(tmp) / "resume.tex"
        acad_path = pathlib.Path(tmp) / "cv.tex"
        bib_path = pathlib.Path(tmp) / "pubs.bib"
        bib_path.write_text(sample_bib, encoding="utf-8")

        assert cmd_scaffold(argparse.Namespace(style="industry", out=str(ind_path), bib=None, author=None)) == 0
        assert cmd_scaffold(argparse.Namespace(style="academic", out=str(acad_path), bib=str(bib_path), author="Rivera")) == 0
        errs1, warns1 = lint_resume_tex(ind_path.read_text(encoding="utf-8"))
        errs2, _ = lint_resume_tex(acad_path.read_text(encoding="utf-8"))
        assert not errs1 and not errs2
        assert any("YOUR" in w and "NAME" in w for w in warns1)
        assert "\\textbf{Alex Rivera}" in acad_path.read_text(encoding="utf-8")

    print("[OK] build_and_lint_resume_tex.py self-test passed (templates + BibTeX-to-CV + ATS/LaTeX linter).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold, lint, and compile ATS-safe LaTeX resumes and academic CVs.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in template, BibTeX, and linter tests.")
    sub = parser.add_subparsers(dest="cmd")

    p_sc = sub.add_parser("scaffold", help="Create a starter industry resume or academic CV .tex file.")
    p_sc.add_argument("--style", choices=["industry", "academic"], default="industry")
    p_sc.add_argument("--out", required=True, help="Output .tex path.")
    p_sc.add_argument("--bib", default=None, help="Optional BibTeX file to inject into academic CV publications.")
    p_sc.add_argument("--author", default=None, help="Last name (or full name) to bold in generated publications.")
    p_sc.set_defaults(func=cmd_scaffold)

    p_ln = sub.add_parser("lint", help="Lint a LaTeX resume/CV for ATS hygiene, braces, and placeholders.")
    p_ln.add_argument("--tex", required=True)
    p_ln.set_defaults(func=cmd_lint)

    p_bd = sub.add_parser("build", help="Compile with pdflatex, check Overfull boxes, and verify page limit.")
    p_bd.add_argument("--tex", required=True)
    p_bd.add_argument("--max-pages", type=int, default=0, help="Fail if compiled PDF exceeds this page count (0=no limit).")
    p_bd.set_defaults(func=cmd_build)

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if not hasattr(args, "func"):
        parser.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
