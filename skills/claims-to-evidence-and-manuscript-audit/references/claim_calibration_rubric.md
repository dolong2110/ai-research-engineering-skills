# Claim Calibration Rubric & Evidence Strength Ladder

Every scientific claim in a manuscript must stay at or below the epistemic ceiling of its supporting evidence.

## 1. Five-Tier Evidence Strength Ladder

| Tier | Evidence Type | Permitted Verbs | Forbidden Verbs (Overclaiming) |
| :--- | :--- | :--- | :--- |
| **T1** | Formal proof under explicit assumptions | *proves, guarantees (under Assumptions A1--A3), implies, bounds* | Unqualified *always holds in practice* without checking assumptions |
| **T2** | Controlled causal intervention / counterfactual ablation | *causes, drives, recovers X% of failures, isolates, prevents (in tested regime)* | *universally solves, eliminates all failure modes* |
| **T3** | Multi-seed / multi-backbone matched-budget comparison | *outperforms by +X pp (95% CI ...), improves, reduces tokens by Y%, matches parity on M* | *proves superiority, dramatically beats all models* (when 1 model is at parity) |
| **T4** | Observational / correlational / probing evidence | *correlates with, associates with, co-occurs with, predicts, is consistent with* | *causes, explains why X fails, proves mechanism* |
| **T5** | Unverified intuition / qualitative hypothesis | *we hypothesize, suggests, motivates future investigation* | *demonstrates, confirms, establishes* |

## 2. High-Frequency Numeric Drift Hazards

1. **Abstract vs. Table 1 Desync**: A late re-run updates Table 1 (`85.2%`) while the Abstract still cites the previous checkpoint (`85.6%`). Always audit Abstract numbers against the final generated tables last.
2. **Rounding Discrepancies (`pp` vs. raw subtraction)**: `85.24 - 84.78 = +0.46 pp`, which rounds to `+0.5 pp`, whereas subtracting rounded numbers `85.2 - 84.8` yields `+0.4 pp`. Compute deltas from unrounded floats and note rounding precision (`0.1 pp`) in the caption.
3. **Bolding Errors in LaTeX Tables**: Boldface (`\textbf{...}`) must match the stated metric direction (`↑` = max, `↓` = min) within the *same* comparison tier (never bold a baseline in a row group while ignoring a higher value in the same group, and clarify if oracle/upper-bound rows are excluded from bolding).
4. **Silent Denominator Shifts**: Reporting accuracy on `N=450` in Table 1 and `N=341` (disjoint diagnostic subset) in Table 3 without explicitly printing `n` in each table header and prose sentence.
5. **Cherry-Picked Metric Presentation**: Showing relative error reduction (`-50% error`) when absolute gain is tiny (`98% -> 99%`) without reporting both raw values.

## 3. Universal Quantifier Audit Checklist

Whenever you spot **all, every, always, never, completely, eliminates, guarantees, solves, zero**, verify:
- Is it mathematically guaranteed by a theorem or deterministic invariant? -> Keep, and cite the theorem/invariant.
- Does it hold across every single tested dataset/seed/backbone with exact `k/k` count? -> State the exact count (`8/8 models`, `450/450 prompts`).
- Does even one tested case deviate? -> Qualify honestly (`7 of 8 backbones; parity on SmolLM3-3B`).
