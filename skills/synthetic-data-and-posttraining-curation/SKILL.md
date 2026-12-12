---
name: synthetic-data-and-posttraining-curation
description: >-
  Curate, filter, deduplicate, and audit synthetic SFT, DPO/SimPO preference,
  and GRPO/RLVR verifiable-reasoning datasets before post-training. Detects
  exact & n-gram near-duplicates, eval-benchmark contamination, DPO verbosity/
  length bias, refusal/repetition collapse, and format compliance. Use when
  generating or auditing post-training corpora, distillation traces, or preference
  pairs.
---

# Synthetic Data & Post-Training Dataset Curation

Post-training gains (SFT, DPO/SimPO, GRPO/RLVR, teacher distillation) are dominated by data hygiene. Silently leaked eval prompts, repetitive teacher loops, or systematic length bias in preference pairs can invalidate an entire training run and cause peer-review rejection.

## 1. Mandatory Pre-Training Data Audits

1. **Exact & Near-Duplicate Removal**:
   - Deduplicate prompts **and** prompt-response pairs using normalized text hashing plus character/word $n$-gram Jaccard similarity so repeated synthetic rollouts do not overfit specific templates.
2. **Eval Benchmark Decontamination (Non-Negotiable)**:
   - Screen every synthetic prompt against held-out evaluation benchmarks using normalized $n$-gram overlap (e.g., 5-gram / 8-gram Jaccard or exact substring match) **before** launching training; log exact removal counts for the paper's Data Card.
3. **Preference-Pair Length-Bias Audit (DPO / SimPO / RLHF)**:
   - Measure `mean(len(chosen) - len(rejected))` and the fraction of pairs where `chosen` is longer than `rejected`. If `chosen` is longer in >65% of pairs, DPO will learn a **verbosity reward hack** instead of higher quality—rebalance pairs or apply length-normalized objectives (SimPO / length-controlled DPO).
4. **Verifiability & Collapse Filtering (RLVR / Reasoning Distillation)**:
   - Reject trajectories with degenerate token/line repetition loops, empty answers, canned teacher refusals ("As an AI language model..."), or missing verifiable answer tags (`<think>...</think>`, `\boxed{...}`, valid JSON/code blocks).

## 2. Synthetic & Post-Training Dataset Audit CLI

Run [audit_synthetic_dataset.py](./scripts/audit_synthetic_dataset.py) on SFT (`prompt`, `response`) or preference (`prompt`, `chosen`, `rejected`) JSONL files before starting GPU training:

```bash
# Audit an SFT / reasoning distillation JSONL against a held-out eval benchmark
python3 skills/synthetic-data-and-posttraining-curation/scripts/audit_synthetic_dataset.py \
  --input data/sft_traces.jsonl \
  --eval-file data/eval_prompts.jsonl \
  --require-pattern '\\boxed\{'

# Audit DPO preference pairs for length bias, duplicates, and degenerate completions
python3 skills/synthetic-data-and-posttraining-curation/scripts/audit_synthetic_dataset.py \
  --input data/dpo_pairs.jsonl --mode preference

# Self-test the CLI
python3 skills/synthetic-data-and-posttraining-curation/scripts/audit_synthetic_dataset.py --self-test
```
