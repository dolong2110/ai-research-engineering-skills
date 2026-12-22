---
name: claims-to-evidence-and-manuscript-audit
description: >-
  Audit research manuscripts for claim-to-evidence fidelity, numeric consistency
  across Abstract/prose/tables/JSON-CSV experiment logs, table-bolding accuracy,
  causal overclaiming, and scope hedging. Use this skill when fact-checking a
  paper draft against raw results, building a Claims-to-Evidence Matrix (CEM),
  verifying that prose deltas match tables and logs, or calibrating bold claims
  before submission or camera-ready release.
---

# Claims-to-Evidence & Manuscript Numbers Audit

The fastest way to lose reviewer trust is **prose-vs-data drift**: an Abstract claiming `+5.4 pp` while Table 1 shows `+5.1 pp`, prose claiming *"outperforms across all models"* when one backbone hits parity, a causal verb backed only by correlation, or a bolded table entry that is not the column extremum.

Use this skill after drafting (or after re-running experiments) to guarantee **100% numeric and epistemic alignment** between raw experiment logs, tables, figures, and prose.

## 1. Build the Claims-to-Evidence Matrix (CEM)

Copy [claims_evidence_matrix_template.md](./resources/claims_evidence_matrix_template.md) and log every major claim from the Title, Abstract, Introduction bullets, and Conclusion:

| Column | Requirement |
| :--- | :--- |
| **Claim ID & Exact Quote** | Verbatim sentence from the manuscript. |
| **Evidence Tier** | Classify strictly as **T1 Formal Proof**, **T2 Causal Intervention**, **T3 Controlled Multi-Seed Comparison**, **T4 Observational / Correlational**, or **T5 Hypothesis / Speculation**. |
| **Matched Source** | Exact file/table/figure/theorem pointer (e.g., `outputs/stats_summary.json`, `Tab. 1`, `Thm. 1`). |
| **Boundary / Counter-Slice** | Explicitly list any model, dataset, or regime where the claim does *not* hold (e.g., *"SmolLM3-3B shows parity (-0.9 pp, p=0.52)"*). |
| **Calibration Verdict** | `VERIFIED`, `OVERCLAIMED` (weaken verb or add scope qualifier), or `UNSUPPORTED` (cut claim or run missing experiment). |

## 2. Calibrate Verbs to Evidence Strength

Read [claim_calibration_rubric.md](./references/claim_calibration_rubric.md) before approving headline wording. Core invariant:

- **Never use causal verbs** (*causes, proves, prevents, eliminates, guarantees*) for observational patterns—reserve them strictly for **T1 proofs** or **T2 controlled interventions** (counterfactual ablations, mechanistic edits).
- **Never use universal quantifiers** (*all, always, universally, completely, zero failure*) if even one evaluated slice/model shows parity or nonzero failure—state the exact coverage (`7 of 8 backbones`, `<= 0.22% spillover`).
- **Separate percentage points (`pp`) from relative percentages (`%`)** and verify every delta (`ours - baseline`) directly from raw numbers.

## 3. Automated Numeric, Table-Bolding & Overclaim Audit CLI

Run [audit_claims_and_numbers.py](./scripts/audit_claims_and_numbers.py) to cross-check numbers in a `.tex` or `.md` manuscript against ground-truth `.json`, `.csv`, `.md`, or `.tex` result artifacts, verify `\textbf{...}` table extrema, and flag uncalibrated overclaiming verbs:

```bash
python3 skills/claims-to-evidence-and-manuscript-audit/scripts/audit_claims_and_numbers.py \
  --manuscript paper/main.tex \
  --ground-truth outputs/stats_summary.json \
  --check-tables \
  --tolerance 0.15
```

Pass `--strict` in CI/pre-submission checks to fail on ungrounded numbers, table-bolding contradictions, or unhedged universal claims, or `--json-out audit.json` for programmatic tracking.
