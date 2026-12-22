---
name: peer-review-and-rebuttal-strategy
description: >-
  Write rigorous, venue-calibrated peer reviews (NeurIPS, ICLR, ICML, ACL,
  Nature), run standalone 3-persona pre-submission red-team mock reviews on a
  manuscript draft without external dependencies, and execute high-conversion
  OpenReview rebuttal sprints with Impact-x-Feasibility triage, zero dropped
  questions, diplomatic tone auditing, and character-budget checks. Use this
  skill when reviewing another author's paper, red-teaming your own draft before
  submission, or planning and polishing conference/journal rebuttals.
---

# Peer Review, Red-Team Mock Review & Tactical Rebuttal Strategy

Use this skill for three standalone academic review workflows (no PaperOrchestra installation required): **(A) Reviewing an assigned paper fairly**, **(B) Red-teaming your own manuscript before submission**, and **(C) Executing a high-conversion rebuttal sprint** after reviews arrive.

## 1. Standalone 3-Persona Pre-Submission Red-Team Review

Before submitting a manuscript, simulate three distinct top-venue reviewer lenses from [reviewer_personas_and_rubrics.md](./references/reviewer_personas_and_rubrics.md):

1. **The Skeptical Empiricist**: Audits baseline parity, compute/token matching, single-seed luck, split leakage, and whether an easier baseline explains the gain.
2. **The Formal & Epistemic Auditor**: Checks equation consistency, hidden proof assumptions, causal vs. correlational wording, and claims-to-evidence alignment.
3. **The Busy Area Chair (Clarity & Scope)**: Tests the 5-minute skim path (Title -> Abstract -> Figures -> Tables), checks whether Limitations are honest, and flags presentation bottlenecks.

Synthesize into a **Meta-Review Action Queue** split strictly into **Fatal (Must-Fix Before Submission)** vs. **Fixable Polish**.

## 2. Writing a Venue-Calibrated Peer Review (When Reviewing Others)

Follow the calibrated structure in [reviewer_personas_and_rubrics.md](./references/reviewer_personas_and_rubrics.md):
- **Summary (3–4 neutral sentences)**: Prove you read the paper accurately without editorializing.
- **Strengths (specific, concrete)**: Credit genuine novelty, rigor, or clarity.
- **Weaknesses (severity-ranked: Major vs. Minor)**: Tie every criticism to an exact section, equation, table, or line; separate **fixable** presentation gaps from **fundamental** soundness flaws; never demand out-of-scope benchmarks without justifying why they test the core claim.
- **Actionable Questions**: Number every question (`Q1`, `Q2`, ...) and state clearly *what answer or experiment would raise your score*.
- **Tone & Ethics**: Critique the work, never the authors; flag reproducibility, dataset license, or safety concerns objectively.

## 3. Tactical Rebuttal Sprint Execution

When reviews arrive, copy [rebuttal_triage_matrix_template.md](./resources/rebuttal_triage_matrix_template.md) and execute in order:

1. **Cluster & Triage First**: Map every reviewer weakness/question to an ID (`R1-W1`, `R2-Q2`, ...) and classify by **Impact (Score-Moving vs. Minor)** × **Feasibility (Run New Experiment vs. Clarify Text/Proof)**.
2. **Prioritize Shared High-Impact Experiments**: Solve cross-reviewer bottlenecks with 1–2 crisp new tables placed at the **top of the Global Response**.
3. **Follow the 4-Move Per-Point Reply**:
   - *Acknowledge cleanly* (zero blame, even if the reviewer missed page 5)
   - *Lead with the verdict + new numbers immediately*
   - *Provide concise evidence (table / derivation / pointer)*
   - *Cite the exact manuscript edit* (`Sec. 4.2, Tab. 3, highlighted in blue`).
4. **Enforce OpenReview Character Budgets**: Typically `<= 5,000` chars per comment (`<= 2,500` Global Response, `<= 4,500` per reviewer).

## 4. Automated Rebuttal & Review Quality Auditor

Run [audit_rebuttal_and_review.py](./scripts/audit_rebuttal_and_review.py) to verify zero dropped reviewer items, OpenReview character-limit compliance, non-defensive tone, and manuscript revision pointers (or audit a peer review draft for rubric completeness):

```bash
python3 skills/peer-review-and-rebuttal-strategy/scripts/audit_rebuttal_and_review.py rebuttal \
  --file rebuttal/response_r1.md \
  --expected-ids R1-W1,R1-W2,R1-Q1 \
  --max-chars 5000
```

```bash
python3 skills/peer-review-and-rebuttal-strategy/scripts/audit_rebuttal_and_review.py review \
  --file reviews/paper_1234_review.md
```
