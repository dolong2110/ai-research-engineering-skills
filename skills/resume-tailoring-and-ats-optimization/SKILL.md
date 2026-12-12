---
name: resume-tailoring-and-ats-optimization
description: >-
  Craft, rewrite, and tailor industry SWE, AI/ML Research, Applied Scientist,
  Quantitative Researcher, and Data Science resumes to target job descriptions
  with strict ATS compatibility, XYZ quantified impact bullets, and zero
  fabrication. Use when writing, reviewing, condensing, or tailoring a resume
  for a specific role or job description.
---

# Resume Tailoring & ATS Optimization

Use this skill whenever drafting, auditing, condensing to 1 page, or tailoring a technical/research resume to a target Job Description (JD).

## 1. Non-Negotiable Integrity Guardrails

1. **Zero Fabrication**: Never invent employers, job titles, dates, degrees, GPAs, publications, revenue figures, or speedup metrics. If a bullet lacks numbers, rewrite the technical action cleanly and insert an explicit placeholder like `[METRIC: latency/accuracy/cost delta]` so the user supplies the verified number.
2. **Confidentiality / NDA Guard**: For Quantitative Finance or proprietary industry roles, describe methodology, scale, and relative gains without exposing confidential alpha formulas, client names, or internal-only financials.

## 2. Bullet Engineering (Google XYZ Formula)

Every experience and project bullet must follow:

> **Accomplished `[X]` as measured by `[Y]`, by doing `[Z]`.**

- **Lead with strong technical verbs**: `Architected`, `Engineered`, `Reduced`, `Accelerated`, `Designed`, `Implemented`, `Scaled`, `Trained`, `Deployed`, `Eliminated`, `Proved`, `Published`.
- **Ban weak & cliché phrases**: Never use *"Responsible for"*, *"Worked on"*, *"Helped with"*, *"Assisted in"*, *"Passionate"*, *"Results-driven"*, *"Detail-oriented"*, *"Synergy"*, *"Rockstar"*, or first-person pronouns (`I`, `my`, `we`).
- **Keep bullets crisp**: Target **1–2 lines (15–26 words)** per bullet, front-loading the impact or hardest technical artifact in the first 8 words. Avoid orphan 1–2 word trailing lines.

## 3. Role-Specific Calibration

- **Software Engineering / ML Systems**: Highlight `p50/p99` latency, throughput (`QPS`, `tok/s`), data/user scale, reliability/SLOs, profiling wins, and core languages/systems (`C++`, `Rust`, `Python`, `Go`, `CUDA/Triton`, distributed storage/queues).
- **AI / ML Research Scientist / Applied Scientist**: Highlight first-author peer-reviewed venues (`NeurIPS`, `ICLR`, `ICML`, `CVPR`, `ACL`), reproducible open-source code/weights, model/data scale, and measured benchmark deltas over strong baselines.
- **Quantitative Researcher / Quant Dev**: Highlight statistical modeling, time-series/microstructure/execution research, backtesting rigor, low-latency C++/Python pipelines, and risk-adjusted improvements (Sharpe/slippage/fill-rate) without violating NDAs.

## 4. ATS Parsing Hygiene

To survive Greenhouse, Lever, Workday, iCIMS, and Taleo parsers intact:
- Use a **single-column**, selectable-text PDF (never multi-column text boxes, embedded images/photos, icons for contact details, or progress-bar skill ratings).
- Use standard section headers: `Education`, `Experience`, `Research Experience`, `Publications`, `Projects`, `Technical Skills`.
- Use consistent date formatting (`Mon YYYY – Mon YYYY` or `Mon YYYY – Present`) right-aligned via clean layout, not space-padding.
- Mirror exact JD terminology naturally where truthful (e.g., include both `PyTorch` and `distributed training (FSDP/DDP)` if both appear in the JD and the user actually used them).

## 5. Automated Resume & JD ATS Audit CLI

Run [audit_resume_ats.py](./scripts/audit_resume_ats.py) on any `.tex`, `.md`, or `.txt` resume (optionally against a JD file) to measure bullet quantification rate, weak verbs, AI-slop clichés, length budget, ATS layout traps, and JD keyword gaps:

```bash
# Audit resume bullets, quantification rate, clichés, and ATS hygiene
python3 skills/resume-tailoring-and-ats-optimization/scripts/audit_resume_ats.py \
  --resume resume.tex

# Compare resume against a target Job Description for keyword coverage and gaps
python3 skills/resume-tailoring-and-ats-optimization/scripts/audit_resume_ats.py \
  --resume resume.tex --jd target_jd.txt --target-pages 1

# Self-test the CLI
python3 skills/resume-tailoring-and-ats-optimization/scripts/audit_resume_ats.py --self-test
```
