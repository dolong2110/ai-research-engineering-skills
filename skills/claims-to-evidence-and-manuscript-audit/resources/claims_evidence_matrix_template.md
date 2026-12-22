# Claims-to-Evidence Matrix (CEM) Template

Complete this table before submission or after any experiment refresh. Every quantitative or mechanistic claim in the Title, Abstract, Introduction Contribution Bullets, and Conclusion must appear as a row.

| ID | Section | Exact Claim Quote | Evidence Tier (`T1`--`T5`) | Ground-Truth Source (`file / table / thm`) | Exact Raw Numbers (`ours` vs `base`, `CI` / `p`, `n`) | Exceptions / Boundary Slices | Status (`VERIFIED` / `REVISE` / `CUT`) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| C1 | Abstract | "" | T3 | `outputs/stats_summary.json`, Tab. 1 | | | |
| C2 | Intro B1 | "" | T2 | `outputs/diag_controls.json`, Fig. 3 | | | |
| C3 | Intro B2 | "" | T1 | Sec. 3.4, Thm. 1, App. A | | | |
| C4 | Intro B3 | "" | T3 | Tab. 1, Tab. 2 | | | |
| C5 | Conclusion | "" | T3 | Tab. 1--4 | | | |

## Sign-Off Checks
- [ ] Every numeric value in Abstract and Intro matches final Table/JSON within `±0.1` rounding tolerance.
- [ ] Every `\textbf{}` cell in every LaTeX table matches the true extremum (respecting `↑`/`↓` and excluding designated oracle rows).
- [ ] Zero `T4`/`T5` findings use causal verbs (`causes`, `proves`, `eliminates`).
- [ ] Every universal claim (`all`, `every`, `zero`) specifies exact `k/N` scope and discloses exceptions.
