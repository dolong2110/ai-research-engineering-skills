# Pre-Registration & Kill-Gates Protocol

Freeze and commit this file *before* inspecting held-out evaluation sets.

## 1. Research Problem & Core Thesis
- **Paper Archetype**: `[Method | Diagnostic/Mechanistic | Empirical Law | Theory | Benchmark]`
- **Core Problem & Bottleneck**: What fails today, and why doesn't naive scaling solve it?
- **One-Sentence Thesis**:

## 2. Hypotheses & Pre-Registered Confirmatory Family
- **Primary Hypotheses** (`H1..H3`, each quantitatively falsifiable):
  - `H1`:
  - `H2`:
- **Primary Confirmatory Comparisons** (exact pairs, typically 2--4):
  - Pair 1: `Ours` vs. `Baseline_A` (matched budget/SLA)
  - Pair 2: `Ours` vs. `Steelman_Simple_Baseline`
- **Statistical Test & Multiplicity Control**:
  - Test: `[Paired bootstrap (B=10,000) | Exact McNemar | Paired t-test / Wilcoxon]`
  - Family-wise adjustment: `Holm--Bonferroni` at `alpha = 0.05` across `M = [number]` primary pairs.
- **Data Split Lock**:
  - Calibration / dev split (`n_dev = ...`, fixed seed): used for threshold/hyperparameter tuning ONLY.
  - Held-out eval split (`n_eval = ...`, disjoint UIDs): touched strictly after locking config.

## 3. Steelman Baselines & Confounders
- **Strongest Simple Baseline (Steelman)**:
- **Controlled Confounders**: `[parameter count, token/compute budget, prompt template, decoding temperature, random seeds]`

## 4. Minimal Viable Experiment (MVE) & Kill / Pivot Gates
- **MVE Scope (<10% total compute)**:
- **GO Criterion**: Numeric threshold to scale to full multi-backbone / multi-seed sweep.
- **KILL Criterion**: Numeric threshold that falsifies the core mechanism.
- **Negative-Result Pivot Plan**: If KILL triggers, what diagnostic/mechanistic question do we investigate instead?

## 5. Pre-Mortem (Top 3 Reviewer 2 Objections & Planned Controls)
1. Objection: ... -> Planned control: ...
2. Objection: ... -> Planned control: ...
3. Objection: ... -> Planned control: ...
