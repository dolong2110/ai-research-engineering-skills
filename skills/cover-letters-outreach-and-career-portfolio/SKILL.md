---
name: cover-letters-outreach-and-career-portfolio
description: >-
  Draft concise, high-signal cover letters, cold recruiter/hiring-manager/PI
  outreach emails, referral blurbs, LinkedIn profiles, GitHub portfolio READMEs,
  and resume-to-interview STAR defense banks. Enforces tight word budgets, zero
  cliché openers, and wrong-company copy-paste leak checks. Use when preparing
  application letters, outreach notes, LinkedIn/GitHub profiles, or interview
  prep from a resume.
---

# Cover Letters, Outreach & Career Portfolio Positioning

Use this skill to pair a strong resume/CV with crisp, targeted application writing and interview-ready technical narratives—without generic filler or accidental copy-paste leaks across applications.

## 1. High-Signal Application Formats

### Targeted Cover Letter (220–350 Words, 3 Short Paragraphs)
1. **Paragraph 1 — Specific Hook (2–3 sentences)**: Name the exact team, product, or paper that motivates your application and state your single strongest qualifying credential. Never open with *"I am writing to express my keen interest in..."* or *"To whom it may concern."*
2. **Paragraph 2 — Quantified Proof Points (3–4 sentences or 3 bullets)**: Map 2–3 verified projects/papers from your resume directly onto the top 2 requirements in the JD.
3. **Paragraph 3 — Crisp Close (2 sentences)**: State availability/location and invite a technical conversation.

### Cold Hiring Manager / PI Research Email (75–150 Words)
- **Subject line**: Concrete & scannable (`PhD / ML Systems Intern Inquiry — [Specific Paper/Team]`).
- **Body**: 1 sentence showing you read their recent paper or shipped system → 2 bullet proof points with links (arXiv/GitHub/demo) → 1 low-friction ask + attached 1-page PDF.

### LinkedIn & GitHub Research Portfolio
- **LinkedIn Headline**: `Role / Research Focus | Core Stack or Venues | Signature Outcome` (not *"Aspiring..."* or *"Seeking opportunities"*).
- **GitHub Pinned Repos (4–6)**: Each pinned repo needs a 1-sentence problem statement, architecture diagram or benchmark table, quickstart command, and clean license.

## 2. Resume-to-Interview Defense Cards

For every top project or paper on your resume, maintain a 6-line defense card before interviews:
1. **Problem & Constraints** (latency/memory/budget/data limits)
2. **Design Alternatives Rejected** (why your method beat simpler baselines)
3. **Hardest Technical Bug or Bottleneck** (exact root cause + fix)
4. **Measured Outcome** (exact numbers matching the resume)
5. **Failure Modes / Limitations** (what breaks out-of-distribution)
6. **What You'd Redesign Next** (shows senior engineering/research judgment)

## 3. Automated Cover Letter & Outreach Audit CLI

Run [audit_application_materials.py](./scripts/audit_application_materials.py) before sending any cover letter, cold email, or LinkedIn draft to enforce word budgets, strip cliché openers, catch leftover `[Company]` placeholders, and detect accidental mentions of a previous company:

```bash
# Audit a cover letter and guard against wrong-company copy-paste leaks
python3 skills/cover-letters-outreach-and-career-portfolio/scripts/audit_application_materials.py \
  --file drafts/cover_letter.md --kind cover-letter \
  --target-company "DeepMind" --forbidden-companies "OpenAI,Anthropic,Meta"

# Audit a cold PI / hiring-manager outreach email
python3 skills/cover-letters-outreach-and-career-portfolio/scripts/audit_application_materials.py \
  --file drafts/pi_email.txt --kind cold-email --target-company "ETH Zurich"

# Self-test the CLI
python3 skills/cover-letters-outreach-and-career-portfolio/scripts/audit_application_materials.py --self-test
```
