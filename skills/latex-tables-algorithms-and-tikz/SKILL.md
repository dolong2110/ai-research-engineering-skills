---
name: latex-tables-algorithms-and-tikz
description: >-
  Craft publication-grade LaTeX benchmark tables (`booktabs`, `\cmidrule`, bold
  best / underlined runner-up, delta columns, `table*`/`resizebox`), crisp
  algorithmic pseudocode (`algorithm2e` / `algpseudocode` with complexity bounds),
  and clean vector TikZ/PGFPlots diagrams. Use this skill when converting result
  CSVs to LaTeX tables, writing algorithm blocks, or designing vector figures in LaTeX.
---

# Publication-Grade LaTeX Tables, Algorithms & Vector TikZ

## 1. Automated CSV-to-`booktabs` LaTeX Table Generator

Stop hand-editing `\\` and `&` alignment bugs or risking copy-paste typos between experiment CSVs and your manuscript! Run [csv_to_latex_table.py](./scripts/csv_to_latex_table.py) to convert any results CSV directly into clean `booktabs` LaTeX with automatic **bold best**, **underlined second-best**, direction arrows (`↑`/`↓`), and safe LaTeX escaping:

```bash
python3 skills/latex-tables-algorithms-and-tikz/scripts/csv_to_latex_table.py \
  --input runs/table1.csv \
  --label-col Method \
  --metrics "Seen_J:max,Unseen_J:max,Null_S:min" \
  --caption "Main comparison on Ref-AVS. Best in bold, second-best underlined." \
  --label tab:main_results \
  --wide
```

## 2. Clean `booktabs` & Multi-Group Table Design Rules

- **Zero vertical rules (`|`)** and **zero `\hline`**: use `\toprule`, `\midrule`, `\cmidrule(lr){2-4}`, and `\bottomrule`.
- **Visual Scannability**: Separate baseline families from your method with `\midrule`, tint your method row subtly (`\rowcolor{gray!10}` via `colortbl`/`xcolor`), and place units (`%`, `ms`) and optimization direction (`\uparrow`/`\downarrow`) once in column headers.
- **Fit Without Tiny Unreadable Text**: Prefer `\setlength{\tabcolsep}{4pt}` or promoting to `\begin{table*}[t]` before shrinking with `\resizebox{\linewidth}{!}{...}`.

## 3. Algorithmic Pseudocode (`algorithm2e` / `algpseudocode`)

For **Algorithms, ML, RL, and Optimization** papers:
- Always specify **Input** (with types/dimensions), **Output**, and **Time/Space Complexity** right in the algorithm header or caption.
- Use mathematical symbols identical to Section 3 prose—never dump raw Python variable names (`my_tmp_list_2`) into a formal Algorithm block!
- Add crisp right-aligned inline comments (`\tcp*{...}` or `\Comment{...}`) explaining *why* non-obvious steps run (e.g., `O(\log N)` heap update or `stop-gradient`).

## 4. Clean Vector Diagrams with TikZ / PGFPlots

- Prefer **PGFPlots** (`.csv` via `\addplot table`) or **Matplotlib vector PDF** (`pdf.fonttype = 42`) for data plots so fonts match LaTeX body typography identically.
- For **TikZ architecture diagrams**, define reusable `\tikzset` styles (consistent node widths, 2–3 muted colorblind-safe fills, `>=Stealth` arrows, explicit relative positioning via `positioning` library: `right=1.2cm of enc`) rather than brittle magic pixel coordinates.
