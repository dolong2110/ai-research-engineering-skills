# Academic Prose Craft, Scientific Rigor & LaTeX Anti-Patterns

## 1. Reader-Expectation Prose Principles (Gopen & Swan)

Readers do not parse technical prose word-by-word neutrally; they expect structural cues:

1. **Topic Position (Start of Sentence) = Familiar Ground**: Open with the entity, metric, or link already introduced in the previous sentence so the reader knows *whose story* this sentence continues.
2. **Stress Position (End of Sentence) = New & Most Important Point**: Put the headline result, mechanism, or contrast at the very end of the sentence, where emphasis naturally lands.
   - *Weak*: *"A 79.2% token reduction without accuracy degradation is achieved by our router on Qwen3.5-4B."* (buries the actor and ends on the model name)
   - *Strong*: *"On Qwen3.5-4B, our router preserves accuracy while cutting generation tokens by **79.2%**."*
3. **Keep Subject and Verb Close**: Avoid stuffing 20+ words of qualifiers between subject and main verb.
   - *Weak*: *"The router, which after calibrating thresholds on a disjoint 60-prompt development split inspects early entropy trajectories over K=16 tokens, prevents loops."*
   - *Strong*: *"Calibrated on a disjoint 60-prompt dev split, the router inspects K=16 early entropy steps to halt loops."*
4. **Action in the Verb, Not Nominalizations**: Replace heavy noun abstractions (*perform an evaluation of*, *conduct an analysis of*, *make an optimization to*) with direct verbs (*evaluate*, *analyze*, *optimize*).
5. **Logical Flow (Old -> New Chain)**: Sentence $i$'s stress position should feed sentence $i+1$'s topic position.

---

## 2. Scientific Scholarship Anti-Patterns (Lipton Guardrails)

Audit every draft against four classic ML scholarship failure modes:

| Failure Mode | Symptom in Draft | Corrective Action |
| :--- | :--- | :--- |
| **Failure to Distinguish Explanation vs. Speculation** | Presenting an untested intuition as proven fact (*"This works because attention heads align semantically."*). | Explicitly separate observation (*"We observe..."*), hypothesis (*"We hypothesize..."*), and causal verification (*"Intervention A confirms..."*). |
| **Failure to Identify Sources of Empirical Gain** | Claiming an entire complex system drives gains when one preprocessing trick or extra compute budget does the work. | Isolate every component via leave-one-out ablations and matched-budget baselines; credit the actual driver honestly. |
| **Mathiness** | Inserting decorative equations, loose informal notation dressed up as theorems, or undefined symbols to look "rigorous." | Keep notation minimal and exact; prove stated theorems rigorously (stating every assumption explicitly); cut equations never referenced again. |
| **Suitcase Words & Misuse of Technical Terms** | Overloaded anthropomorphic words (*"understands"*, *"reasons deeply"*, *"thinks"*, *"hallucinates"* without operational definition) or using *"significant"* without a statistical test. | Define metrics operationally (*"passes deterministic regex/AST check"*, *"reduces loop rate from 58.4% to 2.7%"*) and reserve *"statistically significant"* strictly for reported tests ($p < \alpha$). |

---

## 3. Banned AI-Slop, Puffery & Direct Rewrites

| Avoid (AI-Slop / Vague Hype) | Prefer (Direct Scientific Prose) |
| :--- | :--- |
| *"In recent years, deep learning has witnessed remarkable progress..."* | Start immediately with the concrete technical problem and bottleneck. |
| *delve into, tapestry, testament to, pivotal, realm, foster, underscore, intricate, meticulous, revolutionize, groundbreaking, paradigm shift* | *analyze, demonstrate, central, domain, enable, confirm, complex, careful, improve, new* |
| *"It is worth noting that..."* / *"Interestingly, we observe that..."* | Delete the throat-clearing; state the finding directly. |
| *"Our novel and comprehensive framework..."* | Let Contribution bullets and empirical deltas carry novelty; use *"novel"* $\le 2$ times total. |
| *"outperforms baselines by a huge / dramatic / significant margin"* | *"improves Unseen $\mathcal{J}$ by $+5.04\%$ over EEMC ($p < 0.01$, paired bootstrap)"* |
| *"As can be clearly seen in Table 1, Table 1 shows that..."* | *"\textbf{TSAM improves unseen generalization.} TSAM exceeds EEMC by $+5.04\%$ $\mathcal{J}$ (\cref{tab:main})..."* |
| *"obviously"*, *"trivially"*, *"it is easy to see"* | Give the 1-line derivation or cite the lemma/appendix proof. |
| *"Moreover, ... Furthermore, ... Additionally, ..."* (chained every sentence) | Use specific logical connectors (*"Because X..."*, *"In contrast..."*, *"Consequently..."*) or drop redundant signposts. |

---

## 4. Mathematical Notation Consistency Standard

Lock one consistent convention across prose, equations, algorithms, tables, and figures:
- **Scalars / indices**: Italic lowercase or uppercase ($x, i, t, N, T, k, \lambda$).
- **Vectors**: Bold lowercase ($\mathbf{x}, \mathbf{q}_i \in \mathbb{R}^d$).
- **Matrices / Tensors**: Bold uppercase ($\mathbf{X} \in \mathbb{R}^{N \times d}$, $\mathbf{F}_t \in \mathbb{R}^{H \times W \times C}$).
- **Sets / Spaces / Losses**: Calligraphic ($\mathcal{D}, \mathcal{V}, \mathcal{L}_{\text{task}}$) or blackboard bold ($\mathbb{R}, \mathbb{E}, \mathbb{P}, \mathbb{I}$).
- **Multi-letter operators**: Roman upright (`\log`, `\exp`, `\sin`, `\max`, `\min`, `\arg\min`, `\operatorname{softmax}`, `\operatorname{MLP}`, `\operatorname{Attn}`, `\operatorname{LN}`, `\operatorname{KL}`), never `$MLP(x)$` (typesets as $M \cdot L \cdot P \cdot (x)$).
- **Norms & Inner Products**: Paired delimiters (`\|\mathbf{x}\|_2`, `\langle \mathbf{u}, \mathbf{v} \rangle`) rather than `||x||` or `<u, v>`.
- **Punctuation in Displayed Equations**: Treat displayed equations as part of the sentence—end with `,` when followed by *"where..."* and `.` at sentence end.

---

## 5. Statistical & Error-Bar Reporting Standard

Whenever reporting empirical metrics:
1. State **uncertainty type** explicitly in the caption/header (`mean ± std`, `95% bootstrap CI` with $B$ resamples, or `SEM`) and **sample/seed count** ($N$ prompts, $S$ seeds).
2. State **metric direction** (`↑` higher is better, `↓` lower is better) in every table header and plot axis.
3. For statistical tests, report **test name + pairing + multiplicity correction + exact $p$-value or CI** (e.g., *"exact McNemar test, Holm–Bonferroni adjusted over 4 primary comparisons, $p_{\text{holm}} = 4.2 \times 10^{-6}$"*).
4. Separate **percentage points (`pp`)** from **relative percentage changes (`%`)** unambiguously (e.g., going from 50% to 60% is `+10 pp` or `+20% relative`).

---

## 6. LaTeX Micro-Typography Checklist

1. **Quotation marks**: Always `` ``...'' `` rather than straight `"..."`.
2. **Dashes**: Hyphen `-` for compound modifiers (`zero-shot`), en-dash `--` for numeric ranges and named pairs (`pages 1--8`, `Holm--Bonferroni`), em-dash `---` for parenthetical breaks.
3. **Non-breaking spaces**: Use `~` before `\cite`, `\citep`, `\ref`, and `\eqref` (`Method~\cite{key}`, `Table~\ref{tab:main}`), or use `\cref{tab:main}` via `cleveref`.
4. **Percentages & units**: Escape `\%` (`43.4\%`) and separate numbers from units with a thin space `\,` (`10\,\text{ms}`, `8\,\text{GPUs}`, `256\,\text{tokens}`).
5. **Tables**: Always use `booktabs` (`\toprule`, `\midrule`, `\bottomrule`, `\cmidrule(lr){2-4}`); never `\hline` or vertical rules `|`. Right-align or decimal-align numbers; put units and `↑`/`↓` in headers.
6. **No Margin Hacking**: Never use negative `\vspace{-...}` to squeeze past page limits—tighten prose, merge redundant columns, or move secondary ablations to the Appendix instead.
7. **Acronyms**: Define every non-standard acronym on first use in the main body (`Conformal Budget-Aware Reasoning Router (C-BARR)`) *and* independently in the Abstract if used there.
