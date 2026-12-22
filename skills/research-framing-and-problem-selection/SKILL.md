---
name: research-framing-and-problem-selection
description: >-
  Evaluate and sharpen early-stage research ideas before writing code: Hamming &
  Heilmeier taste gates, paper-archetype selection (Method, Diagnostic/Mechanistic,
  Empirical Law, Theory, Benchmark), steelmanning / "kill-your-idea" pre-mortems,
  pre-registration of primary comparisons and multiple-testing families, and
  pivoting negative results into high-impact diagnostic papers. Use this skill
  when brainstorming research topics, pressure-testing whether an idea is
  publishable at NeurIPS/ICLR/ICML/ACL, writing a pre-registration plan, or
  reframing surprising or negative findings.
---

# Research Framing, Problem Selection & Pre-Registration

Most papers do not fail in the last week of LaTeX editing—they fail in Week 1 because the problem was underspecified, the hypothesis was unfalsifiable, or the framing fought the empirical reality. Use this skill **before** full experiment sweeps (`scientific-research`) or paper drafting (`writing-papers`).

## 1. The Hamming + Heilmeier Taste Filter

Read [problem_selection_and_framing.md](./references/problem_selection_and_framing.md) when screening candidate ideas. Every publishable direction must pass five sharp gates:

1. **Importance & Bottleneck**: What breaks *today* in a real ML/scientific regime, and why does a scaling-up or prompt-tweak alone fail to solve it?
2. **Counter-Intuitive or Mechanistic Hook**: What will a reader believe *differently* after reading your paper? (Avoid pure *"X + Y = XY"* combinations unless X and Y genuinely conflict.)
3. **Fastest Falsification (Kill Criterion)**: What exact quantitative outcome in a <10% compute Minimal Viable Experiment (MVE) would force you to kill or pivot the idea immediately?
4. **Steelmanning Prior Work**: What is the **strongest simple baseline** (e.g., tuned prompt, linear probe, parameter-matched MLP, temperature/budget control) that could collapse your entire claim? Commit to running it first.
5. **Compute & Data Feasibility**: Can you hit multi-seed / multi-backbone statistical power within your real GPU/API budget?

## 2. Choose the Right Paper Archetype

Match your framing to what your evidence genuinely proves—never force a diagnostic discovery into a weak "yet another method" wrapper:

- **Method / Algorithm Paper**: Introduces a clean mechanism solving a concrete bottleneck; must dominate matched-budget baselines and survive mechanism-swap ablations.
- **Diagnostic / Mechanistic Paper**: Isolates *why* a widely used paradigm fails via controlled counterfactual interventions; even a simple mitigation works if the causal diagnosis is airtight.
- **Empirical Law / Science-of-AI Paper**: Maps predictable scaling, failure regimes, or evaluation confounders across diverse model families (`>= 5` models or `>= 3` regimes).
- **Theory + Verification Paper**: Proves tight, non-vacuous bounds or impossibility results whose assumptions are explicitly checked empirically.
- **Benchmark / Curation Paper**: Exposes a real blind spot in existing evals with contamination guards, inter-annotator agreement, and hard baselines.

## 3. Pre-Register Primary Comparisons & Kill Gates

Before running final test sets, copy and freeze [preregistration_and_kill_gates_template.md](./resources/preregistration_and_kill_gates_template.md) (committed in git!). Lock:
- Exact **primary confirmatory comparisons** (typically 2–4 pairs) and multiplicity correction (`Holm-Bonferroni` at $\alpha = 0.05$).
- Disjoint **dev/calibration vs. held-out test splits** (zero test-set threshold tuning).
- Explicit **Go / Pivot / Kill gates**—including a **Negative-Result Pivot Plan** (how an unexpected parity or failure transforms into a sharp diagnostic/confounder finding rather than wasted compute).

## 4. Automated Research Pitch & Pre-Registration Readiness Scorer

Run [score_research_proposal.py](./scripts/score_research_proposal.py) on any Markdown or YAML research pitch / pre-registration document to score Hamming/Heilmeier completeness, kill-gate falsifiability, steelman baseline coverage, and multiple-testing discipline:

```bash
python3 skills/research-framing-and-problem-selection/scripts/score_research_proposal.py \
  --file docs/preregistration.md
```
