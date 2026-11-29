---
name: systematic-literature-review-and-surveys
description: >-
  Conduct systematic literature reviews, PRISMA-style multi-database paper
  screening (arXiv, OpenAlex, Semantic Scholar, PubMed), structured taxonomy and
  comparison matrices, and BibTeX deduplication/normalization (auto-preferring
  peer-reviewed venues over arXiv preprints). Use this skill when writing survey
  papers, systematic Related Work tables, or curating reading lists.
---

# Systematic Literature Reviews & Survey Papers

Use this skill when building comprehensive survey papers, structured Related Work comparison matrices, or clean multi-source `.bib` libraries across arXiv, OpenAlex, Semantic Scholar, and PubMed.

## 1. PRISMA-Style Transparent Screening Protocol

1. **Multi-Database Query Plan**:
   - Define explicit Boolean search strings, date bounds, and target venues (using the installed **Scientific Literature** and **Chemistry** database skills plus `deep-research` for parallel scouting).
   - Log exact funnel counts for reproducibility: **Identified** -> **After Deduplication** -> **Title/Abstract Screened** -> **Full-Text Assessed** -> **Included** (with explicit exclusion reasons!).
2. **Design a Conceptual Taxonomy (Never an Annotated Bibliography)**:
   - Cluster papers along **2–4 orthogonal design axes** (e.g., *Input Modality × Inductive Bias × Supervision Regime × Failure Mode*).
   - Summarize the field in **1 Master Comparison Table** (`Paper | Year | Paradigm | Dataset/Domain | Complexity | Open Code | Key Limitation`) so readers grasp the entire landscape in 30 seconds.
3. **Synthesize Open Problems with Evidence**:
   - Tie every claimed "open challenge" to concrete quantitative gaps observed across the surveyed table (e.g., *"Only 2/18 Financial LLM papers evaluate strictly post-cutoff"*).

## 2. BibTeX Deduplication & Normalization CLI

Merging citations from arXiv, Google Scholar, Semantic Scholar, and OpenAlex routinely produces duplicate keys (an arXiv preprint *and* the published NeurIPS/ICLR/ACL entry!) and broken title capitalization (`llm` instead of `{LLM}`).

Run [dedup_and_normalize_bib.py](./scripts/dedup_and_normalize_bib.py) on one or more `.bib` files to deduplicate by normalized title, automatically prefer peer-reviewed conference/journal entries over arXiv preprints, protect technical acronyms (`{LLM}`, `{NLP}`, `{GNN}`, `{SAM}`, `{PPO}`, `{GRPO}`, `{SMILES}`, `{E(3)}`, `{SE(3)}`), and export a clean `.bib` + summary table:

```bash
python3 skills/systematic-literature-review-and-surveys/scripts/dedup_and_normalize_bib.py \
  --inputs refs_a.bib refs_b.bib \
  --out-bib clean_references.bib \
  --out-md literature_table.md
```
