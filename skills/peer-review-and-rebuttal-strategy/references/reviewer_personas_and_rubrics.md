# Reviewer Personas, Calibrated Rubrics & Diplomatic Rebuttal Playbook

## 1. Three Pre-Submission Red-Team Personas

| Persona | Primary Questions Asked | Common Fatal Findings Caught |
| :--- | :--- | :--- |
| **Skeptical Empiricist** | Are baselines tuned fairly? Are token/FLOP/param budgets matched? Are seeds/CIs reported? Does a trivial baseline match? | Hidden budget mismatch, missing mechanism-swap ablation, cherry-picked dataset subset, single-seed noise. |
| **Formal & Epistemic Auditor** | Do equations match prose and code? Are all theorem assumptions stated and verified? Do causal verbs match controlled interventions? | Undefined symbols, silent assumption violation, correlational evidence described as causal proof, Abstract-vs-Table drift. |
| **Busy Area Chair** | Does the 5-minute skim path sell the story? Is the contribution narrow or general? Are limitations honest? | Buried takeaway, unclear Page-1 teaser, defensive/strawman Related Work, disguised humblebrag limitations. |

## 2. Calibrated Top-Venue Review Rubric (NeurIPS / ICLR / ICML / ACL)

Every complete peer review must explicitly cover six required sections:
1. **Summary**: Concise neutral summary of problem, method, and main empirical/theoretical claims.
2. **Strengths**: Concrete positive points grounded in the paper.
3. **Weaknesses**: Separated into **Major** (soundness, missing core control, unbacked headline claim) vs. **Minor** (typos, notation polish, secondary ablations), each citing specific sections/tables/lines.
4. **Questions**: Numbered, answerable questions (`Q1..Qn`) with explicit guidance on what would raise confidence/score.
5. **Limitations & Ethical/Broader Impact Check**: Whether the authors honestly disclose failure modes, compute/data risks, and licensing.
6. **Scores & Confidence**: Soundness (1--4), Presentation (1--4), Contribution (1--4), Overall Rating (1--10 or venue scale), and Confidence (1--5).

### Constructive Review Guardrails
- **Do not** request giant unrelated datasets just to inflate review length—explain *which specific hypothesis* a requested experiment tests.
- **Do not** write dismissive or ad hominem phrasing (*"this paper is trivial"*, *"authors clearly lack basic understanding"*).
- **Distinguish** between *"I couldn't find X"* (check Appendix first!) and *"X is genuinely absent."*

## 3. High-Conversion Diplomatic Rebuttal Transformations

| Defensive / Score-Losing Phrasing | Constructive / Score-Raising Rewrite |
| :--- | :--- |
| *"The reviewer clearly misunderstood our method..."* | *"Thank you for raising this—our exposition in Sec. 3.2 was ambiguous. To clarify directly, ..."* |
| *"As we already clearly stated on page 4..."* | *"We appreciate this pointer; we briefly noted this in Sec. 3.1 (L142) and have now promoted it to a dedicated callout in Sec. 3.2."* |
| *"Running that baseline is completely out of scope and unreasonable."* | *"We ran a focused probe on [subset] within the rebuttal window (Table R2 below), confirming [result], and explicitly scoped [full domain] in Limitations (Sec. 6)."* |
| *"We will add this in the camera-ready version."* (with zero evidence) | *"We have added the exact ablation in Table R1 below and updated Sec. 4.3 (blue text in the revised PDF)."* |
