---
name: master-career-profile-and-resume-factory
description: >-
  Maintain one structured master career profile (YAML/JSON source of truth) and
  deterministically compile role-tailored resumes (SWE, ML/AI Research, Quant,
  Academic CV) into ATS-safe LaTeX, Markdown, or JSON Resume without drifting
  versions or fabricating metrics. Use when managing multiple resume variants,
  building a canonical career ledger, or generating JD-ranked resumes from a
  master profile.
---

# Master Career Profile & Resume Factory

Stop maintaining 5 conflicting resume files (`resume_swe.tex`, `resume_ml.tex`, `resume_quant.tex`, `cv_academic.tex`). Keep **one canonical, fact-checked Master Career Profile** (`career_profile.yaml` or `.json`) and deterministically project role-targeted resumes from it.

## 1. Workflow: Single Source of Truth -> Targeted Resumes

1. **Initialize or Populate `career_profile.yaml`**:
   - Start from [career_profile_template.yaml](./resources/career_profile_template.yaml) via `career_profile_factory.py init`.
   - Record **every** verified degree, role, project, publication, award, talk, service role, and skill once—tagging each bullet and project with target tracks (`ml`, `swe`, `quant`, `research`, `systems`, `academic`) and an `impact` score (`1–5`).
   - **Zero-Fabrication Contract**: Never invent employers, titles, dates, or numbers. Any unverified metric stays marked `[METRIC: ...]` and is caught by `validate` before export.
2. **Validate the Master Profile**:
   - Run `career_profile_factory.py validate` to catch missing required fields, unbalanced dates, unfilled placeholders, and unquantified bullets.
3. **Project Role-Targeted & JD-Ranked Resumes**:
   - Run `career_profile_factory.py build` with `--role` (`swe`, `ml`, `quant`, `research`, `academic`), optional `--jd target_jd.txt`, and `--format` (`tex`, `md`, or `json-resume`).
   - The factory ranks bullets/projects/publications by `role_tag_match + jd_keyword_overlap + impact_priority`, trims to fit 1 page (or retains the full publication/service record for `--role academic`), escapes all LaTeX special characters safely, and prints a traceability summary.
4. **Verify Output Before Sending**:
   - Chain directly into `resume-tailoring-and-ats-optimization/scripts/audit_resume_ats.py` (JD keyword gap & cliché audit) and `latex-resume-and-academic-cv/scripts/build_and_lint_resume_tex.py` (ATS LaTeX lint + `pdflatex` 1-page gate).

## 2. Career Profile Factory CLI

Run [career_profile_factory.py](./scripts/career_profile_factory.py):

```bash
# 1. Create a starter master career profile
python3 skills/master-career-profile-and-resume-factory/scripts/career_profile_factory.py init \
  --out ./career_profile.yaml

# 2. Validate schema completeness, placeholders, and bullet quantification
python3 skills/master-career-profile-and-resume-factory/scripts/career_profile_factory.py validate \
  --profile ./career_profile.yaml

# 3. Compile role-targeted ATS-safe LaTeX resume ranked against a target JD
python3 skills/master-career-profile-and-resume-factory/scripts/career_profile_factory.py build \
  --profile ./career_profile.yaml --role ml --jd target_jd.txt \
  --format tex --max-bullets 3 --max-projects 2 --out ./resume_ml.tex

# 4. Export full Academic CV (.tex) or portable JSON Resume (.json)
python3 skills/master-career-profile-and-resume-factory/scripts/career_profile_factory.py build \
  --profile ./career_profile.yaml --role academic --format tex --out ./cv_academic.tex

python3 skills/master-career-profile-and-resume-factory/scripts/career_profile_factory.py build \
  --profile ./career_profile.yaml --role swe --format json-resume --out ./resume.json

# Self-test the CLI
python3 skills/master-career-profile-and-resume-factory/scripts/career_profile_factory.py --self-test
```
