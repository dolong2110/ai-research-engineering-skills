---
name: writing-papers
description: >-
  Author, structure, edit, and polish high-impact academic research papers across
  Title, Abstract, Introduction, Related Work, Methodology, Experiments, Discussion,
  and Limitations for top ML/CS/science venues (NeurIPS, ICLR, ICML, CVPR, ACL,
  Nature). Enforces figure-first storyboarding, reader-expectation prose (Gopen &
  Swan), Lipton-grade scientific rigor, mathematical notation consistency,
  self-contained captions, LaTeX micro-typography, and zero AI-slop prose. Use this
  skill whenever drafting, restructuring, revising, or polishing scientific
  manuscripts or sections.
---

# Writing High-Impact Academic Papers

Use this skill when drafting new manuscript sections, elevating rough drafts (`raw_draft_paper.tex`) to top-conference quality (NeurIPS, ICLR, ICML, CVPR, ACL, Nature), or editing human-written LaTeX/Markdown papers. For IEEE/ACM venue formatting macros specifically, pair with `research-paper-writer`; for quantitative prose-vs-table verification, pair with `claims-to-evidence-and-manuscript-audit`.

## 1. Pre-Writing Lock: Storyboard Before Prose

Never begin a paper by typing the Introduction from top to bottom. Lock these four artifacts first (see [storyboarding_and_revision_checklist.md](./references/storyboarding_and_revision_checklist.md)):

1. **One-Sentence Thesis**: State the single core idea a reviewer should remember a week later (*"We show that [mechanism/phenomenon], enabling [concrete outcome] under [regime]."*).
2. **Figure & Table Storyboard (The 5-Minute Skim Path)**: Outline every Figure and Table title, axes, baselines, and 1-sentence takeaway *before* writing prose. A busy reviewer skimming **Title -> Abstract -> Figures -> Tables** must grasp the entire story without reading body text.
3. **Claims-to-Evidence Contract**: List 3–4 falsifiable contributions and map each to the exact section, theorem/equation, table, or ablation that proves it.
4. **High-Coherence Drafting Order**:
   `Storyboards -> Preliminaries & Notation -> Method -> Experiments & Analysis -> Introduction -> Related Work -> Limitations & Conclusion -> Abstract & Title (last)`.

## 2. Rhetorical Blueprints by Section

Read [section_blueprints.md](./references/section_blueprints.md) before drafting or restructuring any major section. Core invariants:

- **Title**: Specific, searchable, and mechanism-driven (`[Short Name]: [Core Mechanism] for [Problem/Regime]`). Avoid empty hype (*"Towards Universal..."*, *"A Novel Framework for..."*).
- **Abstract (5-Move Arc, 150–230 words)**:
  1. *Context & Stakes* (1 sentence, no throat-clearing)
  2. *Concrete Bottleneck in Prior Work* (1 sentence)
  3. *Key Insight & Mechanism* (1–2 sentences)
  4. *Specific Quantitative Results* (1–2 sentences with exact deltas, sample/model scope, and efficiency/uncertainty cues)
  5. *Broader Takeaway / Scope* (optional 1 sentence). **Never put `\cite{}`, `\ref{}`, or undefined acronyms in the Abstract.**
- **Introduction (1–1.5 pages, 5-Paragraph Funnel)**:
  - Open with the *problem and bottleneck*, anchor immediately to a **Page-1/2 Teaser Figure** (`\cref{fig:teaser}`) contrasting prior failure vs. your mechanism, state the **Key Insight** crisply, summarize headline results, and end with **3–4 verifiable Contribution Bullets**—each forward-referencing its exact proof (`\cref{sec:...}`, `\cref{tab:...}`, `\cref{thm:...}`).
- **Problem-First Concrete Example**: Before introducing heavy notation or abstract equations, walk the reader through a concrete, minimal running example showing *why* standard methods fail and *how* your idea resolves it.
- **Related Work**: Organize along **2–4 conceptual axes** (never chronological *"Paper A did X. Paper B did Y."*). Give prior work fair credit—no strawmen—and end each thematic paragraph with an explicit contrast sentence explaining how your formulation differs.
- **Methodology**: Present top-down: *Preliminaries & Notation -> System Overview (`\cref{fig:overview}`) -> Core Modules* (each following **Design Goal -> Equation -> Intuition, Edge Cases & Complexity**). Define every symbol immediately around its first equation.
- **Experiments**: Structure subsections around explicit **Research Questions (`RQ1..RQ4`)** or bold analytical takeaway lead-ins (`\textbf{State eviction recovers 90.3\% of loop failures.}`). Strictly separate **matched-budget main comparisons** from **exploratory / follow-up / adaptive variants** so reviewers never confuse experimental budgets. Never merely narrate table cells—explain *why* patterns occur and report honest parity or failure slices.
- **Limitations & Conclusion**: State concrete technical boundary conditions (assumptions, compute regimes, negative slices, failure modes)—never disguised humblebrags.

## 3. Reader-Expectation Prose & Scientific Rigor

Read [academic_style_and_anti_patterns.md](./references/academic_style_and_anti_patterns.md) for detailed sentence craft, Lipton-grade scholarship rules, and LaTeX conventions:

- **Topic & Stress Positions (Gopen & Swan)**: Open each sentence with familiar context (**topic position**) and place the new, most important technical point at the end (**stress position**). Keep subject and main verb close; prefer concrete active verbs over nominalizations.
- **Topic-Sentence Skeleton Test**: Reading *only* the first sentence of every paragraph in a section must yield a coherent, complete logical argument. One central claim per paragraph.
- **Explanation vs. Speculation (Lipton Rigor)**: Clearly distinguish proven causal mechanisms (interventions/proofs) from observational hypotheses. Reserve *"statistically significant"* strictly for reported tests ($p$-values, confidence intervals, test name, and $n$). Avoid "mathiness" (decorative formalism that obscures rather than clarifies).
- **Zero AI-Slop Puffery**: Ban cliché openings (*"In recent years..."*) and LLM buzzwords (*delve, tapestry, testament, pivotal, groundbreaking, paradigm shift, intricate, underscore, realm, foster, meticulous, revolutionize*). Use *"novel"* at most twice in the entire manuscript.
- **Self-Contained Captions**: Every figure/table caption states **(1) What is shown**, **(2) Metric/unit/error-bar definition (`↑`/`↓`, std vs. 95% CI, $n$ seeds)**, and **(3) The 1-sentence takeaway**.
- **LaTeX Micro-Typography**: Non-breaking `~` before `\cite`/`\ref` (or `\cref`), `` ``...'' `` quotes, `--` en-dashes for ranges (`10--15`), upright operators (`\log`, `\exp`, `\operatorname{softmax}`), punctuation inside displayed equations, `booktabs` with zero vertical lines `|`, and zero negative `\vspace` margin hacking.

## 4. 4-Pass Revision, Dual Pre-Submission Audit & Visual QA

Revise drafts in four focused passes (see [storyboarding_and_revision_checklist.md](./references/storyboarding_and_revision_checklist.md)): **(1) Structure & Topic-Sentence Skeleton -> (2) Claims-to-Evidence & Math Audit -> (3) Clarity & Gopen–Swan Flow -> (4) Micro-Typography, Rendered Visual QA & Submission Gate**.

Before declaring any manuscript ready for submission:
- **Dual Independent Audit**: Run (i) a **First-Time-Reader Clarity Audit** (define every acronym/symbol/variant on first use, eliminate internal code/run idioms, reference every equation/figure/table, separate strict-parity main tables from follow-up variants, split 50+ word parentheticals) and (ii) a **Senior Conference Reviewer Forensic Audit** (verify every number, uniform per-column statistical test family, proof domain vs. OOD assumptions, table bolding, and 100% BibTeX parity against raw JSON/CSVs).
- **Rendered PDF & Figure Inspection**: Compile (`tectonic` / `pdflatex` + `bibtex`) with **0 Overfull `\hbox`** and exact venue page limits (trim widow/orphan lines instead of hacking `.sty` spacing or negative `\vspace`), render key pages and plots to PNGs, and visually inspect them for label/inset overlaps, clipped legends, cramped appendix tables, or page spillover.
- **Dual-Deliverable Sync**: Keep double-blind (`Anonymous Authors`, checklist, 0 leaks) and preprint/arXiv (clean author metadata, standalone `.bbl`, no line numbers/checklist) `.tex`/`.pdf` bundles synchronized from one canonical source, and record deferred directions in `docs/FOLLOWUP_PAPERS.md`.

Always run [manuscript_prose_lint.py](./scripts/manuscript_prose_lint.py) after drafting or editing `.tex` / `.md` manuscripts:

```bash
python3 skills/writing-papers/scripts/manuscript_prose_lint.py \
  --file paper/main.tex \
  --single-file
```

Pass `--strict` in CI/release checks to fail on warnings, or `--json-out report.json` for programmatic evaluation harnesses.
