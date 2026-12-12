---
name: latex-resume-and-academic-cv
description: >-
  Scaffold, lint, and compile ATS-safe 1-page industry LaTeX resumes and
  multi-page academic/research CVs (PhD, postdoc, research scientist, faculty).
  Includes clean pdflatex templates, BibTeX-to-CV publication formatter with
  bolded author highlighting, ATS Unicode checks, and page-count/overfull box
  verification. Use when creating, formatting, or compiling a LaTeX resume or CV.
---

# LaTeX Resume & Academic CV Engineering

Use this skill to produce crisp, typographically balanced, ATS-extractable PDFs for both **1-page Industry Resumes** (SWE / ML / Quant) and **Multi-Page Academic / Research CVs**.

## 1. Industry Resume vs. Academic CV Standards

| Dimension | 1-Page Industry Resume (`--style industry`) | Academic / Research CV (`--style academic`) |
| :--- | :--- | :--- |
| **Page Limit** | Strictly **1 page** (2 pages only for Staff/Principal/10+ yrs) | Multi-page (typically 2–5 pages; no arbitrary 1-page cap) |
| **Section Priority** | Education (new grad) or Experience (experienced) → Projects/Publications → Technical Skills | Education → Research Interests → Publications (peer-reviewed vs. preprints) → Research Experience → Awards/Grants → Talks → Teaching & Reviewing |
| **Publications** | Top 2–4 venues inline or brief `Selected Publications` section | Complete bibliography with **bolded self-name**, equal-contribution `*`, venue, and links (arXiv/code) |
| **ATS Hygiene** | Single-column, `\pdfgentounicode=1`, standard fonts, zero photos/icons/progress bars | Clean single-column layout, clickable `\href` links, consistent citation style |

## 2. Included Templates

- [industry_resume_template.tex](./resources/industry_resume_template.tex) — Clean 1-page ATS-safe single-column LaTeX resume (`pdflatex`-ready, zero exotic fonts or broken Unicode ligatures).
- [academic_cv_template.tex](./resources/academic_cv_template.tex) — Structured academic & research scientist CV template with grouped publications, research experience, service/reviewing, and honors.

## 3. Scaffold, BibTeX-to-CV, Lint & Compile CLI

Run [build_and_lint_resume_tex.py](./scripts/build_and_lint_resume_tex.py) to initialize a resume/CV, convert a `.bib` file into formatted CV publication items (bolding your name automatically), lint for ATS/LaTeX errors, or compile and enforce page limits:

```bash
# 1. Scaffold an ATS-safe 1-page industry resume or academic CV (optional --bib auto-imports publications!)
python3 skills/latex-resume-and-academic-cv/scripts/build_and_lint_resume_tex.py scaffold \
  --style industry --out ./resume.tex

python3 skills/latex-resume-and-academic-cv/scripts/build_and_lint_resume_tex.py scaffold \
  --style academic --out ./cv.tex --bib ./publications.bib --author "Rivera"

# 2. Lint .tex for ATS Unicode mapping, unsafe layouts, unescaped symbols, and placeholders
python3 skills/latex-resume-and-academic-cv/scripts/build_and_lint_resume_tex.py lint \
  --tex ./resume.tex

# 3. Compile with pdflatex, check Overfull boxes, enforce page limit, and verify pdftotext extraction
python3 skills/latex-resume-and-academic-cv/scripts/build_and_lint_resume_tex.py build \
  --tex ./resume.tex --max-pages 1

# Self-test the CLI
python3 skills/latex-resume-and-academic-cv/scripts/build_and_lint_resume_tex.py --self-test
```
