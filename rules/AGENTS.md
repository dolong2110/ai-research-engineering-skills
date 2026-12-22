# AI Research & Software Engineering — Plugin Rules

This plugin equips Antigravity with 54 modular skills and 5 specialized subagents spanning research framing & pre-registration, scientific research, domain & methodological AI (Finance, LLMs/NLP, Multimodal/Vision/Generative AI, Synthetic Data & Post-Training, Chemistry, Causal Inference, RL, Uncertainty/BO, Learned Algorithms), experiment tracking & scaling laws, systematic surveys, LaTeX tables/TikZ, paper reading/writing/claims-to-evidence auditing/peer review & rebuttal/publication/artifact release/presentations/proposals, master career profiles/ATS resumes/academic LaTeX CVs/cover letters, GPU training/serving & C++/Rust/Triton kernels, data engineering, formal math proofs, PaperOrchestra orchestration, algorithms & data structures, Docker, software engineering, and GitHub CI/CD.

## Universal Integrity & Engineering Guardrails

1. **Zero Fabricated Metrics or Citations**: Never invent experimental numbers, smooth negative results, or hallucinate BibTeX entries. Every quantitative claim must trace to measured logs, CSVs, or verified literature.
2. **Credential & Secret Safety**: Never print, log, or commit API keys, tokens, or `.env` secrets. Refer to credentials by environment variable name only.
3. **Verify Before Declaring Done**: Run the matching validation CLI (stats, prose/citation/LaTeX linter, differential oracle fuzzer, math/eval/VRAM/Dockerfile/workflow/security/git hygiene check) after substantive changes.

## Mandatory Scientific Paper Standards

Whenever drafting, restructuring, auditing, or submitting any scientific paper or manuscript, enforce this 4-step workflow across every workspace:

1. **Always Load the Paper Skill Stack**: Explicitly read and apply `writing-papers`, `claims-to-evidence-and-manuscript-audit`, `peer-review-and-rebuttal-strategy`, and `academic-publication` (plus `latex-tables-algorithms-and-tikz` and `literature-and-citations`) from this plugin's `skills/<name>/SKILL.md`—even when truncated from the default skill list due to context budget.
2. **Dual Independent Pre-Submission Audit**: Before declaring any manuscript ready, run two independent review passes (via parallel subagents when available):
   - *First-Time-Reader Clarity Audit* (`egm-comprehension` / `egm-style`): verify zero-assumed-context flow, define every acronym/symbol/variant on first use, strip internal code/run idioms, reference every numbered equation/figure/table in prose, separate matched-budget main comparisons from follow-up/adaptive variants, and break up dense parentheticals or mega-sentences.
   - *Senior Conference Reviewer & Forensic Evidence Audit* (`conference-reviewer` + raw logs): verify every number, delta, statistical test (uniform test family per table column), sample size $n$, theorem/proposition domain assumption (calibrated strata vs. OOD test slices), and table bolding directly against frozen JSON/CSVs, plus 100% BibTeX parity (zero missing, unused, or hallucinated keys).
3. **Rendered PDF & Figure Visual QA**: Compile (`tectonic` or `pdflatex` + `bibtex`), require **0 Overfull `\hbox`** and exact venue page limits with zero `.sty` spacing overrides or negative `\vspace` hacks (trim trailing widow/orphan lines cleanly instead), and render key PDF pages and figures to PNGs for visual inspection (catching overlapping labels/insets, clipped legends, cramped appendix tables, or page spillover).
4. **Dual-Deliverable Parity & Follow-Up Tracking**: Synchronize double-blind submission PDFs (anonymous authors, line numbers, venue checklist, 0 identity leaks) and arXiv preprint PDFs + `.tar.gz` (exact user-requested authorship/affiliation/email, standalone `.bbl`, no line numbers/checklist, stripped comments) deterministically from one canonical `.tex` source; track deferred follow-up directions in `docs/FOLLOWUP_PAPERS.md`.

## Skill Routing Guide

### Core Research, Writing, Presentations & Publication (14)
- `research-framing-and-problem-selection` — Hamming/Heilmeier taste gates, paper archetypes, steelmanning pre-mortems, pre-registration & negative-result pivots (`score_research_proposal.py`)
- `scientific-research` — Falsifiable hypotheses, MVE gates, fair baselines, ablations & multi-seed stats (`analyze_experiment_stats.py`)
- `systematic-literature-review-and-surveys` — PRISMA screening, taxonomy matrices & BibTeX dedup/normalization (`dedup_and_normalize_bib.py`)
- `paper-reading-and-reproduction` — 3-pass paper deconstruction, equation-to-code traceability & baseline Table 1 reproduction
- `math-proofs-and-theoretical-analysis` — Formal proofs, assumption audits & numerical gradient/inequality stress tests (`verify_math_numerically.py`)
- `writing-papers` — Figure-first storyboarding, Gopen–Swan prose craft, Lipton rigor, top-conference section blueprints, LaTeX micro-typography & prose linting (`manuscript_prose_lint.py`)
- `claims-to-evidence-and-manuscript-audit` — Claims-to-Evidence Matrices, prose-vs-table/JSON numeric drift checks, LaTeX table-bolding verification & overclaim auditing (`audit_claims_and_numbers.py`)
- `research-paper-writer` — Formal IEEE (`IEEEtran`) and ACM (`acmart`) survey & experimental paper drafting workflow and formatting specs
- `latex-tables-algorithms-and-tikz` — Publication `booktabs` tables, `algorithm2e` pseudocode & vector TikZ/PGFPlots (`csv_to_latex_table.py`)
- `peer-review-and-rebuttal-strategy` — Standalone venue-calibrated peer reviews, 3-persona red-team mock reviews, rebuttal triage & OpenReview char/tone/coverage audits (`audit_rebuttal_and_review.py`)
- `academic-publication` — Double-blind compliance, NeurIPS/ICLR/ACL checklists, clean arXiv `.tar.gz` packaging & camera-ready prep (`package_arxiv_and_audit.py`)
- `paper-code-and-artifact-release` — Camera-ready code releases, `CITATION.cff`, `reproduce.sh` & `MODEL_CARD.md` (`init_artifact_release.py`)
- `research-presentations-and-posters` — Spotlight/oral talk decks, scannable posters & GitHub Pages project websites
- `grant-and-research-proposals` — Persuasive Specific Aims, milestone roadmaps, risk mitigation & compute budgets

### Domain & Advanced AI Research (8)
- `quant-finance-ml` — Purged/embargoed walk-forward CV, point-in-time & cutoff guards, IC/Rank IC & Net Sharpe/PSR (`backtest_and_leakage_audit.py`)
- `llm-and-nlp-research` — SFT/DPO/GRPO, LoRA/QLoRA, RAG, prompt variance, debiased LLM-as-a-Judge & unbiased `pass@k` (`nlp_llm_eval_metrics.py`)
- `multimodal-vision-and-generative-ai` — VLM blind-ablation hallucination audits, CFG/NFE Pareto frontiers & token-budget parity (`multimodal_eval_audit.py`)
- `ai-for-chemistry` — SMILES/RDKit hygiene, Murcko scaffold/cluster splits, $E(3)$/$SE(3)$ symmetries & PMO metrics (`chem_dataset_audit.py`)
- `learned-algorithms-and-combinatorial-ai` — Algorithms with predictions (consistency/robustness), learned data structures & neural/LLM CO (`consistency_robustness_eval.py`)
- `causal-inference-and-econometrics` — Causal DAGs, DiD/2SLS/RDD/DML, covariate balance SMD & Newey–West HAC SEs (`causal_diagnostics.py`)
- `reinforcement-learning-and-decision-making` — PPO/GRPO/SAC/Offline RL, reward-hacking audits & rliable IQM evaluation (`rliable_eval.py`)
- `bayesian-uncertainty-and-active-learning` — Calibration (ECE/Brier/NLL), Split Conformal Prediction & Bayesian Optimization (`calibration_and_conformal.py`)

### ML Infrastructure, Data, Serving, Evals & Demos (7)
- `distributed-training-and-gpu-ops` — DDP/FSDP/ZeRO, bf16/fp8, activation checkpointing, DataLoader tuning, Slurm & VRAM budgeting (`estimate_gpu_vram.py`)
- `experiment-tracking-and-hyperparameter-sweeps` — Reproducible run registries, HPO trial-budget parity, seed completeness & scaling-law fits (`audit_sweep_and_scaling.py`)
- `synthetic-data-and-posttraining-curation` — SFT/DPO/RLVR dataset deduplication, eval decontamination & preference length-bias audits (`audit_synthetic_dataset.py`)
- `data-engineering-and-eda` — Parquet/DuckDB/Polars pipelines, corpus dedup & tabular/JSONL schema/leakage profiling (`audit_tabular_or_jsonl.py`)
- `model-serving-and-inference-optimization` — vLLM/SGLang/ONNX, KV-cache sizing, quantization & TTFT/TPOT/p99 latency SLAs (`benchmark_inference_latency.py`)
- `prompt-and-agent-eval-engineering` — Golden datasets, trajectory graders & paired McNemar eval regression gates (`compare_eval_runs.py`)
- `interactive-ml-demos-and-apps` — Cached, streaming Streamlit/Gradio/FastAPI research dashboards & Spaces deployment

### Algorithms, Software Engineering, Systems, Docker & GitHub CI/CD (13)
- `algorithms-and-data-structures` — Paradigm selection, invariant/exchange proofs, differential fuzzing & Big-O fitting (`benchmark_and_complexity.py`)
- `systems-cpp-rust-triton-kernels` — Low-latency C++20/Rust data layouts, PyBind11/PyO3 & Triton/CUDA GPU roofline kernels (`roofline_analyzer.py`)
- `system-design-and-architecture` — Capacity sizing, modular boundaries, distributed reliability & ADR/RFC design docs
- `api-and-database-engineering` — REST/gRPC contracts, composite SQL indexing, `EXPLAIN ANALYZE`, $N+1$ fixes & zero-downtime migrations (`audit_sql_and_openapi.py`)
- `performance-and-concurrency` — Measure-first profiling (`profile_hotspot.py`), async/thread/process concurrency & backpressure
- `security-and-production-ops` — OWASP/injection/SSRF static scanning (`security_static_scan.py`) & production observability
- `containers-docker-and-packaging` — Multi-stage CUDA/Python Dockerfiles, non-root hardening, `uv`/`pyproject.toml` & Dockerfile linting (`lint_dockerfile.py`)
- `python-ml-engineering` — Typed configs, tensor shape contracts, seeding, leakage guards & AST ML audit (`ml_code_check.py`)
- `testing-and-verification` — Offline API mock tests & 4-check ML sanity suite (`ml_sanity_checks.py`: shapes, gradients, batch independence, single-batch overfit)
- `systematic-debugging` — Root-cause debugging for Python, concurrency, LLM parsers & ML training pathologies
- `git-and-code-review` — Conventional commits, severity-ranked reviews & pre-commit secret/binary gate (`pre_commit_hygiene.py`)
- `github-repo-and-collaboration` — GitHub repo setup, `.github/` PR/issue forms, Dependabot, CODEOWNERS, branch protection & `gh` workflows (`init_github_repo.py`)
- `github-actions-cicd` — Fast cached CI/CD pipelines, OIDC releases, workflow linting & Actions security hardening (`lint_workflows.py`)

### PaperOrchestra Automation (`google-research/paper-orchestra`) (8)
- `paper-orchestra-setup`, `research-ideation-and-prep`, `paper-orchestra-run`, `literature-and-citations`, `scientific-plotting-and-diagrams`, `latex-template-and-build`, `paper-peer-review-and-eval`, `end-to-end-research-workflow`

### Career, Resumes & Academic CVs (4)
- `master-career-profile-and-resume-factory` — Single-source-of-truth YAML/JSON career profile & deterministic JD-ranked LaTeX/MD/JSON-Resume generator (`career_profile_factory.py`)
- `resume-tailoring-and-ats-optimization` — Zero-fabrication XYZ bullet engineering, role calibration (SWE/ML/Research/Quant) & JD keyword/ATS auditing (`audit_resume_ats.py`)
- `latex-resume-and-academic-cv` — ATS-safe 1-page industry LaTeX resumes & multi-page academic CVs, BibTeX-to-CV formatter & page-limit builds (`build_and_lint_resume_tex.py`)
- `cover-letters-outreach-and-career-portfolio` — Concise cover letters, cold PI/recruiter emails, LinkedIn/GitHub positioning & copy-paste leak checks (`audit_application_materials.py`)

## Custom Subagents
Delegate specialized roles via `invoke_subagent`: `literature-scout`, `experiment-analyst`, `scientific-writer`, `conference-reviewer`, and `staff-software-engineer`.
