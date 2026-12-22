# Section-by-Section Blueprints & Reviewer Expectations

## 1. Title & Abstract

### Title Checklist
- **Formula**: `[Memorable Short Name]: [Core Mechanism] for [Specific Problem / Regime]` (or crisp empirical claim for diagnostic/law papers: *"Why X Fails Under Y: Diagnosis and Z"*).
- **Tests**: Would a researcher searching Google Scholar find it? Does it convey *how* it works rather than vague hype? Avoid *"Towards..."*, *"On the..."*, *"A Novel Unified Framework for..."*.

### Abstract (5-Move Arc, 150–230 Words)
1. **Context & Stakes (1 sentence)**: Define the task and why it matters—zero broad *"In recent years, LLMs have revolutionized..."* preamble.
2. **Concrete Bottleneck (1 sentence)**: Pinpoint the exact technical failure mode or missing capability in existing methods.
3. **Key Insight & Mechanism (1–2 sentences)**: State the core idea and how your method operationalizes it.
4. **Quantitative Proof (1–2 sentences)**: Report exact headline numbers, baseline deltas, uncertainty/scope (e.g., *"across 8 models (0.8B–35B), cutting tokens by 73% while improving accuracy by +12.7 to +55.9 pp"*).
5. **Takeaway / Generality (0–1 sentence)**: One crisp implication or boundary condition.
- **Hard Bans**: No `\cite{}`, no `\ref{}` / `\cref{}`, no unexplained abbreviations, no unbacked superlatives (*"dramatically outperforms SOTA"*).

---

## 2. Introduction (The 5-Paragraph Funnel, 1–1.5 Pages)

1. **Paragraph 1 — Problem & Stakes**: Name the concrete setting and why solving it matters practically or scientifically.
2. **Paragraph 2 — The Concrete Bottleneck**: Pinpoint *why* current paradigms fail (architectural mismatch, scaling instability, confounder, compute ceiling). Point directly to `\cref{fig:teaser}` (left) illustrating the failure mode.
3. **Paragraph 3 — Key Insight (The "Aha" Moment)**: State your central hypothesis in one unmistakable sentence (*"Our key insight is that..."*). Explain *why* this removes the bottleneck intuitively before diving into math.
4. **Paragraph 4 — Method Realization & Empirical Headline**: Summarize the concrete components implementing your insight (`\cref{fig:teaser}`, right) and give the headline experimental findings across regimes, including efficiency/overhead and honest scope.
5. **Paragraph 5 — Verifiable Contributions (3–4 Bullets)**:
   - Every bullet must be **specific, falsifiable, and forward-referenced** to the exact section, equation, theorem, or table that proves it:
     - **Diagnosis / Formulation (`\cref{sec:diag}`):** Quantify phenomenon $X$ across $M$ models/benchmarks and isolate root cause $Y$ via controlled interventions.
     - **Method / Theory (`\cref{sec:method}`, `\cref{thm:risk}`):** Introduce mechanism $Z$ with complexity $O(\cdot)$ and provable guarantee $G$.
     - **Empirical Validation (`\cref{sec:exp}`, `\cref{tab:main}`):** Demonstrate $+X.X$ pp gain and $Y\times$ speedup over $K$ strong baselines across $D$ datasets, plus ablations and failure analysis.

---

## 3. Concrete Running Example Before Heavy Formalism

Following Simon Peyton Jones' rule (*"Give the intuition and a concrete example before the general formalism"*):
- Right after Problem Formulation (or inside Section 2/3.1), walk through **one concrete minimal instance** (a single prompt, graph, sequence, or 3-step trajectory) showing:
  1. What a standard baseline does and the exact point where it breaks.
  2. What your method computes at that step and why it succeeds.
- Reviewers who understand the concrete example will forgive dense notation later; reviewers lost in abstract definitions on page 3 rarely recover.

---

## 4. Related Work (Dimensional Taxonomy, Not a Laundry List)

- **Structure**: Partition prior literature into **2–4 conceptual axes** (e.g., *Training-Time Alignment*, *Inference-Time Control*, *Mechanistic Diagnostics*). Never write chronological lists (*"Smith (2022) did A. Lee (2023) did B."*).
- **Fairness**: Describe prior work accurately and generously; avoid strawman criticisms. Remember your reviewers are often the authors of the papers you cite.
- **Explicit Contrast**: End each subsection/paragraph with 1–2 sentences contrasting *exact assumptions, inputs, or trade-offs*: *"Unlike [A, B], which require gradient updates on labeled traces, our router operates strictly at inference time with zero backbone finetuning."*
- **Placement**: Put Related Work early (Section 2) only if readers *must* know prior formulations to understand Section 3; otherwise put it after Experiments (Section 5/6) so readers reach your core contribution by Page 3.

---

## 5. Methodology (Top-Down Clarity)

- **Preliminaries & Notation (`3.1`)**: Define input domain $\mathcal{X}$, output space $\mathcal{Y}$, tensor shapes (e.g., $\mathbf{H} \in \mathbb{R}^{T \times d}$), and base equations *once*. Include a compact notation summary if the paper exceeds 12 core symbols.
- **System Overview (`3.2` + `\cref{fig:overview}`)**: Walk left-to-right through the overview figure in one paragraph using the **exact same module names and math symbols** drawn in the figure.
- **Core Modules (`3.3`, `3.4`, ...)**: Follow a repeatable 3-beat cadence per module:
  1. *Design Goal*: One sentence stating what sub-problem this component solves.
  2. *Formulation*: Numbered equations (`\begin{equation}...\label{eq:...}\end{equation}`) punctuated as part of the surrounding English sentence.
  3. *Why This Form & Complexity*: Anticipate reviewer objections (*"Why not a simple threshold/MLP?"*, *"What is the runtime/memory cost?"*).
- **Training, Calibration & Inference Summary (`3.5`)**: Unified objective, exact hyperparameter lock (dev vs. test split), and clean pseudocode (`algorithm2e`) when control flow has loops or branching.

---

## 6. Experiments (RQ-Driven & Budget-Honest)

Structure the section so reviewers never ask *"Why is this table here?"*:
- **Experimental Setup**: Benchmarks & splits (exact sizes $N$), metrics with direction (`↑`/`↓`), baselines grouped by family, compute/decoding parity rules, and pointer to Appendix for full hyperparameters.
- **Main Strict Comparison (`RQ1`)**:
  - Separate **strict matched-budget / matched-SLA primary comparisons** (Table 1) from **exploratory, unconstrained, or follow-up extensions** (separate table or clearly demarcated horizontal section).
  - Lead every paragraph with a **bold analytical takeaway** (`\textbf{Routing preserves non-degenerate accuracy while cutting loops by 95\%.}`), never *"Table 1 shows the results."*
  - Report uncertainty (mean ± std or 95% bootstrap CI), sample size $N$, and multiple-testing adjusted $p$-values where statistical claims are made.
  - Explicitly address any dataset, backbone, or metric where a baseline matches or wins—explain *why*.
- **Ablations & Mechanism Controls (`RQ2`)**:
  - Test both **leave-one-out** (what breaks without each piece?) and **mechanism swap / counterfactual control** (does a parameter-matched naive substitute explain the gain?).
- **Scaling, Sensitivity & Efficiency (`RQ3`)**:
  - Sweep key hyperparameters across $\ge 3$ settings; report wall-clock latency, memory, and parameter/token overhead alongside accuracy.
- **Qualitative & Failure-Mode Analysis (`RQ4`)**:
  - Inspect worst-performing slices and include side-by-side success *and* failure examples.

---

## 7. Discussion, Limitations & Appendix Discipline

- **Limitations**: Dedicate a concrete paragraph or section to technical boundary conditions: violated assumptions, failure regimes, compute overhead, language/modality scope, and potential misuse/broader impact. Never write fake weaknesses (*"We only tested on 12 benchmarks; scaling to 100 is left to future work"*).
- **Conclusion (1 crisp paragraph)**: Synthesize the validated scientific takeaway and 1–2 concrete open questions unlocked by your findings—do **not** copy-paste the Abstract.
- **Appendix Discipline**: The main paper must stand completely on its own; reviewers are not obligated to read the Appendix. Put full proofs, hyperparameter tables, prompt templates, per-slice breakdowns, and ethics checklists in the Appendix, and cross-reference them cleanly.

---

## 8. The Topic-Sentence Skeleton Test

Before finalizing any section, extract **only the first sentence of every paragraph** in order. Check:
1. Does the sequence read like a logical mini-outline with smooth transitions?
2. Does every paragraph advance **one** distinct claim?
3. Are there buried takeaways sitting in sentence 5 that should be promoted to sentence 1?
If the skeleton rambles or repeats itself, restructure the paragraphs *before* line-editing word choice.
