# Problem Selection, Paper Archetypes & Turning Negative Results into Impact

## 1. Five Classic Idea Traps (Catch Before Spending Compute)

| Trap | Warning Sign | Fix / Reframe |
| :--- | :--- | :--- |
| **The "X + Y" Mashup** | *"We combine LoRA with MoE for medical QA"* with no identified tension between X and Y. | Identify the **exact conflict** when naively combining X and Y; solve that conflict specifically. |
| **Moving-Target Wrapper** | The entire gain disappears when the next base model release drops 3 months later. | Anchor the contribution on a **structural, scaling, or architectural invariant** (e.g., KV-cache bottleneck, recurrent state interference, conformal risk bound) that survives model upgrades. |
| **Strawman Baseline Syndrome** | Comparing a heavily tuned system against an untuned default repo baseline. | **Steelman first**: tune the strongest simple baseline (e.g., budget-matched decoding, linear/MLP probe) before claiming gains. |
| **Unfalsifiable Story** | No MVE outcome could ever disprove the hypothesis because every failure is explained away post hoc. | Write numeric **Kill Criteria** before touching the test set. |
| **Metric Without Decision Value** | Improving a proxy metric by +0.8% while costing 4× latency or breaking an unmeasured safety/format slice. | Define a **strict Pareto / utility objective** jointly measuring accuracy, compute/tokens, and worst-slice safety. |

## 2. The "Kill-Your-Idea" Pre-Mortem (15-Minute Exercise)

Imagine your paper just received **three Reject scores (3/3/4)** at NeurIPS/ICLR. Write down the top 3 reasons Reviewer 2 killed it *before* you run your experiments:
1. *"Why didn't they compare against simple baseline $B$ with matched token/parameter budget?"*
2. *"Is the gain real or just prompt/seed/leakage variance on one small model family?"*
3. *"Do the causal claims in Section 1 actually follow from correlational probes in Section 4?"*

Turn every pre-mortem objection into a concrete control experiment or scope boundary in your pre-registration plan.

## 3. Pivoting Negative or Mixed Results into High-Impact Papers

A hypothesis failing on a subset (or altogether) is often **more scientifically valuable** than a marginal +0.5% SOTA bump—if you pivot cleanly:
1. **Regime Boundary Discovery**: Your method wins strongly on 6 models and hits parity on 2. Do *not* hide the 2 models! Diagnose *what architectural or training property separates the two regimes* (e.g., recurrent DeltaNet vs. dense softmax, calibration size, task horizon). Reviewers reward honest regime maps.
2. **Confounder / Evaluation Audit**: If a widely cited SOTA method collapses when a subtle leak, decoding bug, or budget mismatch is fixed, you have a **high-citation diagnostic paper** (*"Are Gains from X Really Driven by Y?"*).
3. **Counterfactual Mechanistic Paper**: When an initial fix works only partially, design paired counterfactual interventions (`strip`, `swap`, `evict`, `truncate`) to pinpoint the exact causal locus.
