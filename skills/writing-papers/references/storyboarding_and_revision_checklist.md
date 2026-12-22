# Figure-First Storyboarding & 4-Pass Revision Checklist

## Part A: Whitesides Figure-First Storyboard (Complete Before Drafting)

Fill this compact blueprint before writing body paragraphs:

```markdown
### 1. Core Thesis (1 Sentence)
- Problem + Mechanism + Verified Payoff:

### 2. Target Venue & Budget
- Venue: [NeurIPS / ICLR / ICML / CVPR / ACL / Nature] | Limit: [8 / 9 pages]
- Paper Archetype: [Method | Diagnostic / Mechanistic | Theoretical | Benchmark / Dataset]

### 3. Visual Storyboard (The 5-Minute Skim Path)
- Figure 1 (Page 1/2 Teaser): [Left: failure of prior work; Right: our mechanism + headline Pareto/gain]
- Figure 2 (Method Overview): [Exact boxes, tensor shapes, and math symbols matching Section 3]
- Table 1 (Main Strict Comparison): [Matched budget/SLA baselines, metrics with ↑/↓, uncertainty & N]
- Table 2 / Figure 3 (Ablation & Mechanism Control): [Leave-one-out + parameter-matched / counterfactual swap]
- Figure 4 / Table 3 (Scaling, Sensitivity, Efficiency, or Failure Analysis): [...]

### 4. Claims-to-Evidence Contract
| # | Verifiable Claim (Intro Bullet) | Evidence Type (Proof / Causal / Empirical) | Exact Pointer |
| :--- | :--- | :--- | :--- |
| C1 | ... | ... | Sec. X, Tab. Y |
| C2 | ... | ... | Sec. X, Fig. Y |
| C3 | ... | ... | Sec. X, Thm. Y |
```

---

## Part B: The 4-Pass Manuscript Revision Protocol

Never try to fix structure, math, word choice, and LaTeX formatting in a single pass. Run four dedicated passes:

### Pass 1 — Narrative & Topic-Sentence Skeleton (Macro Structure)
- [ ] Read **only** Title -> Abstract -> Section Headings -> Figures/Tables -> Captions. Does the full contribution come through cleanly in <5 minutes?
- [ ] Extract the **first sentence of every paragraph** in Introduction, Method, and Experiments. Does it form a clean logical argument without jumps or repetition?
- [ ] Does every Introduction Contribution Bullet forward-reference an exact section, theorem, table, or figure?
- [ ] Are main strict-parity comparisons visually separated from follow-up/exploratory extensions?

### Pass 2 — Claims-to-Evidence & Mathematical Integrity
- [ ] Cross-check **every single number** in the Abstract, Introduction, Conclusion, and Captions against the tables and raw experiment logs (run `skills/claims-to-evidence-and-manuscript-audit/scripts/audit_claims_and_numbers.py`).
- [ ] Check every equation: are all symbols defined around first use, consistent with Figure 2, dimensionally valid, and explicitly referenced via `\eqref{...}` (zero unused labels)?
- [ ] Check every theorem/proposition assumption against the actual evaluation set (explicitly separate calibrated i.i.d. strata from test-only OOD slices and verify bounds on both).
- [ ] Check every causal verb (*"causes"*, *"prevents"*, *"proves"*, *"eliminates"*): is it backed by a formal proof or controlled intervention, or should it be calibrated (*"associates with"*, *"reduces by X%"*)?
- [ ] Check every statistical claim and table column: are uncertainty type, sample/seed count, test name, and multiplicity adjustment stated, and does each column use a **uniform** test family without silently mixing Holm/exact/mid-$p$ values?

### Pass 3 — Clarity, Sentence Energy & Anti-Slop (Gopen & Swan)
- [ ] Run a **First-Time-Reader Clarity Audit**: zero undefined acronyms/abbreviations, zero internal code/experiment IDs (e.g., flag names or internal run codes), zero dense 50+ word parentheticals or 80+ word mega-sentences, and clear bold lead-ins in multi-topic result subsections.
- [ ] Run `skills/writing-papers/scripts/manuscript_prose_lint.py` and resolve all style, AI-slop, undefined-acronym, and rigor warnings.
- [ ] Tighten bloated sentences: cut throat-clearing (*"In this work, we propose to..."* -> *"We propose..."*), move key numbers/insights to the sentence **stress position**, and replace nominalizations with active verbs.
- [ ] Cut 10–15% of redundant words (and trim 1–3 word trailing widow/orphan lines) to buy breathing room for crisp figures, white space, and exact page-limit fit without `.sty` hacks.

### Pass 4 — LaTeX Micro-Typography, Rendered Visual QA & Dual-Deliverable Gate
- [ ] Run `skills/literature-and-citations/scripts/audit_citations.py` (100% BibTeX parity: zero missing or unused keys; peer-reviewed venues preferred over stale arXiv preprints).
- [ ] Compile cleanly (`tectonic` or `pdflatex` + `bibtex`) with **zero undefined references** and **zero Overfull `\hbox` warnings**; verify exact venue page limit (e.g., Conclusion ends cleanly on the final allowed page and References start on the next page).
- [ ] **Visual PNG Inspection**: render key PDF pages and every figure to PNG (`pymupdf` / `pdf2image`) and visually inspect them to catch overlapping inset/axis labels, clipped legends, cramped appendix tables (insert `\clearpage` before wide tables if needed), or awkward page breaks.
- [ ] Verify all PDF figures embed Type 1 / TrueType fonts (`pdf.fonttype = 42`), are legible in grayscale / colorblind-safe palettes, and sit at the top (`[t]`) of the page where first discussed.
- [ ] Verify **Dual-Deliverable Parity**: run double-blind leak audits (`skills/academic-publication/scripts/package_arxiv_and_audit.py audit` / repo anonymity script) on the anonymous submission PDF & supplementary zip, and verify clean author/affiliation/email metadata + standalone `.bbl` compilation on the preprint PDF and arXiv `.tar.gz`.
