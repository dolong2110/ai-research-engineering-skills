# AI Research & Engineering Skills (Antigravity Plugin)

A complete, batteries-included **Google Antigravity** plugin bundling **54 modular skills**, **5 specialized subagents**, **45 runnable Python audit/benchmark/scaffolding CLIs**, a **4-tier plugin evaluation harness**, and always-on scientific & software engineering rules.

Built for interdisciplinary AI/ML/DL/LLM research across **Quantitative Finance**, **LLMs & NLP**, **Multimodal/Vision & Generative AI**, **Synthetic Data & Post-Training**, **AI for Chemistry**, **Algorithms & Data Structures**, **ML Systems & Serving**, **Software Engineering & GitHub CI/CD**, and automated paper drafting with **[PaperOrchestra](https://github.com/google-research/paper-orchestra)**.

---

## Quick Install (Share with Friends)

### Option 1: Install Globally as an Antigravity Plugin (Recommended)
Makes all 54 skills, 5 subagents, and rules available automatically across **every** workspace:

```bash
git clone https://github.com/dolong2110/ai-research-engineering-skills.git \
  ~/.gemini/config/plugins/ai-research-engineering-skills
```

Antigravity auto-discovers `plugin.json` on the next turn (you can toggle it anytime in **Customizations**).

### Option 2: Install into a Single Project Workspace
Copy `skills/`, `agents/`, and `rules/AGENTS.md` into your repository's `.agents/` folder:

```bash
git clone https://github.com/dolong2110/ai-research-engineering-skills.git /tmp/ai-skills
mkdir -p .agents
cp -R /tmp/ai-skills/skills /tmp/ai-skills/agents .agents/
cp /tmp/ai-skills/rules/AGENTS.md ./AGENTS.md
```

---

## Included Skills (54)

### 1. Core Research, Theory, Writing, Presentations & Publication (14)
| Skill | Purpose | Included Helper CLI / Assets |
| :--- | :--- | :--- |
| `research-framing-and-problem-selection` | Hamming/Heilmeier taste gates, paper archetypes, steelman pre-mortems, pre-registration & negative-result pivots | `score_research_proposal.py` + `preregistration_and_kill_gates_template.md` (scores falsifiability, split lock, steelman baselines & red flags) |
| `scientific-research` | Falsifiable hypotheses, Heilmeier/MVE gates, fair baselines, 4-axis ablations & multi-seed stats | `analyze_experiment_stats.py` (mean ± std, 95% bootstrap CI, paired $t$-test $p$-values, Cohen's $d$, Markdown + LaTeX `booktabs`) |
| `systematic-literature-review-and-surveys` | PRISMA multi-DB screening, taxonomy matrices & BibTeX cleanup | `dedup_and_normalize_bib.py` (deduplicates arXiv vs. published venues, protects acronyms & exports Markdown survey tables) |
| `paper-reading-and-reproduction` | 3-pass paper deconstruction, appendix hyperparameter mining & Table 1 baseline reproduction | `reproduction_matrix_template.md` |
| `math-proofs-and-theoretical-analysis` | Formal proofs, explicit assumption audits, complexity/convergence/equivariance bounds | `verify_math_numerically.py` (central-difference gradient checker & randomized inequality counterexample hunter) |
| `writing-papers` | Figure-first storyboarding, Gopen–Swan sentence craft, Lipton scholarship rigor, top-conference section blueprints, captions & LaTeX micro-typography | `manuscript_prose_lint.py` + `storyboarding_and_revision_checklist.md` (flags AI-slop, throat-clearing, placeholders, undefined acronyms, abstract rules, negative `\vspace`, vertical rules & math operator bugs) |
| `claims-to-evidence-and-manuscript-audit` | Claims-to-Evidence Matrices, 5-tier evidence calibration, prose-vs-table/JSON numeric drift auditing & table-bolding verification | `audit_claims_and_numbers.py` + `claims_evidence_matrix_template.md` (cross-checks manuscript numbers against JSON/CSV/MD/TEX ground truth & checks `\textbf{}` extrema) |
| `research-paper-writer` | Formal IEEE (`IEEEtran`) and ACM (`acmart`) survey & experimental paper drafting workflow | `ieee_formatting_specs.md`, `acm_formatting_specs.md`, `writing_style_guide.md` |
| `latex-tables-algorithms-and-tikz` | `booktabs` benchmark tables, `algorithm2e` pseudocode & vector TikZ/PGFPlots diagrams | `csv_to_latex_table.py` (CSV -> `booktabs` LaTeX with auto-bold best & underlined runner-up) |
| `peer-review-and-rebuttal-strategy` | Standalone venue-calibrated peer reviews, 3-persona pre-submission red-team mock reviews & OpenReview rebuttal sprint execution | `audit_rebuttal_and_review.py` + `rebuttal_triage_matrix_template.md` (checks char budgets, zero dropped reviewer IDs, defensive tone & review rubric completeness) |
| `academic-publication` | Double-blind compliance, NeurIPS/ICLR/ACL checklists, clean arXiv packaging & camera-ready prep | `package_arxiv_and_audit.py` (double-blind + PDF metadata audit & comment-stripped `arxiv_submission.tar.gz` packager) |
| `paper-code-and-artifact-release` | Camera-ready code release, `CITATION.cff`, `reproduce.sh` & model/dataset cards | `init_artifact_release.py` (scaffolds & audits artifact reproducibility readiness) |
| `research-presentations-and-posters` | 5-min spotlight / 15-min oral talks (Beamer/Slides), A0 posters & GitHub Pages project sites | `talk_and_poster_blueprint.md` |
| `grant-and-research-proposals` | Specific Aims, modular research pitches, risk/mitigation tables & compute budgets | `research_proposal_template.md` |

### 2. Domain & Advanced AI Research (8)
| Skill | Purpose | Included Helper CLI |
| :--- | :--- | :--- |
| `quant-finance-ml` | Purged/embargoed walk-forward CV, point-in-time timestamps, survivorship & LLM cutoff guards | `backtest_and_leakage_audit.py` (IC, Rank IC, ICIR, Gross/Net Sharpe, Sortino, MDD, Turnover, Break-Even bps, PSR) |
| `llm-and-nlp-research` | SFT/DPO/GRPO, LoRA/QLoRA, RAG, matched token budgets, prompt variance & contamination checks | `nlp_llm_eval_metrics.py` (unbiased `pass@k`, position-debiased pairwise LLM-judge, verbosity bias & Cohen's $\kappa$) |
| `multimodal-vision-and-generative-ai` | VLM blind-ablation grounding/hallucination audits, CFG/NFE Pareto frontiers & token-budget parity | `multimodal_eval_audit.py` (POPE/CHAIR hallucination + yes-bias + visual gain + non-dominated Pareto extraction) |
| `ai-for-chemistry` | SMILES/SELFIES/RDKit hygiene, Murcko scaffold/cluster splits, $E(3)$/$SE(3)$ symmetries & PMO | `chem_dataset_audit.py` (invalid SMILES, salt stripping, canonical cross-split leakage & scaffold overlap) |
| `learned-algorithms-and-combinatorial-ai` | Algorithms with predictions (consistency/robustness/smoothness), learned indexes/filters & neural/LLM CO | `consistency_robustness_eval.py` (consistency/robustness curves, Learned Bloom total-byte budget & CO Optimality Gap %) |
| `causal-inference-and-econometrics` | Causal DAGs, DiD/staggered DiD, 2SLS IV, RDD, DML cross-fitting & HAC/clustered SEs | `causal_diagnostics.py` (covariate balance SMD, 2×2 DiD ATE & Newey–West HAC mean tests) |
| `reinforcement-learning-and-decision-making` | PPO/GRPO/SAC/Offline RL, truncation vs. termination, reward-hacking audits & rliable evaluation | `rliable_eval.py` (IQM, stratified bootstrap 95% CIs & Probability of Improvement) |
| `bayesian-uncertainty-and-active-learning` | Probability calibration, Split/Adaptive Conformal Prediction & GP/BoTorch active learning | `calibration_and_conformal.py` (ECE, MCE, Brier, NLL & distribution-free conformal coverage) |

### 3. ML Infrastructure, Data, Serving, Evals & Interactive Demos (7)
| Skill | Purpose | Included Helper CLI |
| :--- | :--- | :--- |
| `distributed-training-and-gpu-ops` | PyTorch DDP/FSDP/ZeRO, bf16/fp8, activation checkpointing, DataLoader & Slurm preemption safety | `estimate_gpu_vram.py` (per-GPU weights/grads/optimizer/activations VRAM & GPU tier estimator) |
| `experiment-tracking-and-hyperparameter-sweeps` | Reproducible run registries, fair HPO trial budgets, multi-seed checks & power-law scaling laws | `audit_sweep_and_scaling.py` (HPO budget imbalance detector, crash/seed audit & log-log scaling-law fitter) |
| `synthetic-data-and-posttraining-curation` | Synthetic SFT, DPO/SimPO preference & GRPO/RLVR dataset deduplication, decontamination & hygiene | `audit_synthetic_dataset.py` (exact/n-gram dedup, eval contamination screen, DPO length-bias & repetition-loop audit) |
| `data-engineering-and-eda` | Parquet/DuckDB/Polars out-of-core pipelines, corpus dedup & Dataset Cards | `audit_tabular_or_jsonl.py` (schema, nulls, quantiles, exact duplicates & cross-split overlap profiler) |
| `model-serving-and-inference-optimization` | vLLM/SGLang/ONNX/TensorRT, KV-cache sizing, FP8/AWQ/INT4 quantization & load testing | `benchmark_inference_latency.py` (TTFT, TPOT, E2E p50/p95/p99, tok/s & SLA gate) |
| `prompt-and-agent-eval-engineering` | Golden test sets, tool-call trajectory grading, failure taxonomies & merge regression gates | `compare_eval_runs.py` (baseline vs. candidate slice diffs, regressed IDs & exact McNemar's test) |
| `interactive-ml-demos-and-apps` | Cached, streaming Streamlit/Gradio/FastAPI model & research dashboards | — |

### 4. Algorithms, Systems, Software Engineering, Docker & GitHub CI/CD (13)
| Skill | Purpose | Included Helper CLI / Assets |
| :--- | :--- | :--- |
| `algorithms-and-data-structures` | Big-O sizing, paradigm selection matrix, exchange/invariant proofs & oracle fuzzing | `benchmark_and_complexity.py` (differential brute-force oracle fuzzing + empirical Big-O & peak memory fitter) |
| `systems-cpp-rust-triton-kernels` | Low-latency C++20/Rust (SoA, SIMD, lock-free, PyBind11/PyO3) & Triton/CUDA GPU kernels | `roofline_analyzer.py` (arithmetic intensity, ridge point, memory-vs-compute diagnosis & utilization) |
| `system-design-and-architecture` | Capacity sizing, deep modules, Ports & Adapters, idempotency, retries, backpressure & ADRs | `adr_and_rfc_template.md` |
| `api-and-database-engineering` | REST/gRPC contracts, cursor pagination, composite SQL indexes, `EXPLAIN ANALYZE` & zero-downtime migrations | `audit_sql_and_openapi.py` (SQL locking/downtime migration linter & OpenAPI pagination/idempotency auditor) |
| `performance-and-concurrency` | Amdahl's Law profiling, `asyncio` vs. threads vs. processes vs. vectorization & lock safety | `profile_hotspot.py` (`cProfile` + `tracemalloc` top CPU/heap hotspot summary) |
| `security-and-production-ops` | OWASP hardening, subprocess/SQL/SSRF/deserialization safety & production observability | `security_static_scan.py` (AST security scanner for Python) |
| `containers-docker-and-packaging` | Multi-stage PyTorch/CUDA/RDKit/TeX Dockerfiles, non-root hardening & `uv`/`pyproject.toml` packaging | `lint_dockerfile.py` (unpinned base tags, root user, cache hygiene, secret-in-`ENV` & `.dockerignore` linter) |
| `python-ml-engineering` | Typed configs, tensor shape contracts, deterministic seeding, `eval()`/`no_grad` hygiene | `ml_code_check.py` (AST ML/Python footgun checker) |
| `testing-and-verification` | Offline API mocks & 4-check ML sanity suite (shapes, gradients, batch independence, 1-batch overfit) | `ml_sanity_checks.py` (reusable 4-invariant ML pre-flight sanity verifier) |
| `systematic-debugging` | Root-cause loop + playbooks for LLM JSON truncation, ThreadPool hangs & training `NaN`s | — |
| `git-and-code-review` | Conventional commits, severity-ranked reviews & pre-commit safety gate | `pre_commit_hygiene.py` (secrets, `>5 MB` checkpoints, conflict markers & syntax checks) |
| `github-repo-and-collaboration` | GitHub repo setup, PR/issue forms, Dependabot, CODEOWNERS, `SECURITY.md`, branch protection & `gh` workflows | `init_github_repo.py` (`init` scaffolder for Python/Node/Plugin/LaTeX + `audit` readiness scorer) |
| `github-actions-cicd` | Fast cached CI/CD pipelines, matrix tests, OIDC releases, LaTeX/Docker builds & Actions security hardening | `lint_workflows.py` (audits `permissions`, `concurrency`, `timeout-minutes`, script injection & pinned actions) |

### 5. PaperOrchestra Automation (8)
Designed to pair with [`google-research/paper-orchestra`](https://github.com/google-research/paper-orchestra):
- `paper-orchestra-setup` (`preflight_check.py`, `env.example`)
- `research-ideation-and-prep` (`prepare_raw_materials.py`, idea & experimental log templates)
- `paper-orchestra-run` (`pipeline_artifacts.md` stage map & selective reruns)
- `literature-and-citations` (`audit_citations.py` offline + Semantic Scholar verifier)
- `scientific-plotting-and-diagrams` (`sync_figures_info.py`)
- `latex-template-and-build` (`compile_and_check_latex.py` static lint + 4-pass compile + 2×2 page grids)
- `paper-peer-review-and-eval` (`run_review_cli.py` wrapper for `AgentReview` + SxS PDF eval)
- `end-to-end-research-workflow` (`research_to_paper_workflow.py` Antigravity `run_workflow` template)

### 6. Career, Resumes & Academic CVs (4)
| Skill | Purpose | Included Helper CLI / Assets |
| :--- | :--- | :--- |
| `master-career-profile-and-resume-factory` | Single-source-of-truth master career profile (`career_profile.yaml`) projected into role-targeted resumes without version drift | `career_profile_factory.py` + `career_profile_template.yaml` (`init`, `validate`, JD-ranked `tex`/`md`/`json-resume` compiler) |
| `resume-tailoring-and-ats-optimization` | Zero-fabrication XYZ bullet engineering, SWE/ML/Research/Quant calibration & ATS keyword tailoring | `audit_resume_ats.py` (bullet quantification %, weak-verb/cliché scan, ATS LaTeX traps & JD keyword gap coverage) |
| `latex-resume-and-academic-cv` | ATS-safe 1-page industry LaTeX resumes & multi-page academic/research CVs | `build_and_lint_resume_tex.py` + `industry_resume_template.tex`, `academic_cv_template.tex` (BibTeX-to-CV bolded author formatter, ATS lint & page-limit build) |
| `cover-letters-outreach-and-career-portfolio` | Targeted cover letters, cold PI/hiring-manager emails, LinkedIn/GitHub profiles & STAR defense cards | `audit_application_materials.py` (word-budget check, cliché filter, placeholders & wrong-company copy-paste leak guard) |

---

## Included Custom Subagents (5)

- `literature-scout` — Prior-work surveys, P0/P1 citation scoping, and hypothesis framing.
- `experiment-analyst` — Baseline/ablation execution and zero-hallucination `experimental_log.md` synthesis.
- `scientific-writer` — Top-conference academic drafting, LaTeX editing, and rebuttal preparation.
- `conference-reviewer` — Double-blind CVPR/ICLR/NeurIPS rubric auditing and claims-to-evidence checks.
- `staff-software-engineer` — System architecture, optimal algorithms/DS, profiling, and security reviews.

---

## Recommended Companion Plugins from the Antigravity Marketplace

For live database, workspace, and browser tooling integrations alongside these 54 custom skills:
- **[Gemini DemoLab](https://github.com/google-gemini/demolab)** (`agy plugin install https://github.com/google-gemini/demolab`) — Official Google Gemini `deep-research` (parallel multi-agent research), `gemini-frontend-design`, and `nano-banana-parallax` (scroll-driven 4K 2.5D parallax storytelling sites).
- **Chemistry** (`antigravity-plugins-official/plugin/chemistry`) — RDKit, ChEMBL, PubChem, QSAR, docking & co-folding.
- **Scientific Literature** (`antigravity-plugins-official/plugin/scientific-literature`) — arXiv, bioRxiv, Europe PMC, OpenAlex, PubMed, ClinicalTrials & openFDA.
- **Science Overview** (`antigravity-plugins-official/plugin/science-overview`) — Overview of Antigravity's official science plugins.
- **Google Slides / Docs / Drive / Sheets / Gmail** — Official Google Workspace plugins for talk decks, docs, and trackers.
- **Chrome DevTools** (`antigravity-plugins-official/plugin/chrome-devtools-plugin`) — Browser debugging, performance & accessibility profiling for ML demos.
- **Gemini API** & **Google Antigravity SDK** — Gemini CLI/SDK, Deep Research & multi-agent orchestration.
- **Context7** (`antigravity-plugins-partners/plugin/context7`), **CodeRabbit** (`antigravity-plugins-partners/plugin/coderabbit`), **Arize AX** (`antigravity-plugins-partners/plugin/arize-skills`).

---

## Local Verification & 4-Tier Skill Evaluation Suite

Run all plugin manifest, skill contract, golden fixture, trigger/routing collision, behavioral rubric, security, workflow lint, and CLI self-test checks locally in seconds:

```bash
./scripts/run_ci.sh
```

Or run the standalone **4-Tier Skill Eval Harness** directly (`evals/`):

```bash
# Run all 4 offline deterministic tiers (contracts, fixtures, trigger routing, behavioral rubrics)
python3 scripts/run_evals.py --tier all

# Inspect per-tier diagnostics or save a JSON report for paired McNemar comparison
python3 scripts/run_evals.py --tier triggers --json-out /tmp/eval_report.json
```

| Eval Tier | Script | What It Enforces Across All 54 Skills |
| :--- | :--- | :--- |
| **Tier 1: Structural & Doc-Sync Contracts** | `evals/eval_contracts.py` | Valid YAML frontmatter & `plugin.json`, progressive-disclosure line budget, zero dead links, 100% skill sync in `README.md` + `rules/AGENTS.md`, zero orphaned scripts, 100% Python compile + `--help` pass, zero leaked secrets/local paths. |
| **Tier 2: Golden Precision & Recall Fixtures** | `evals/eval_fixtures.py` | Runs 100% of helper CLI `--self-test` suites plus positive/negative fixtures (proving tools catch real bugs AND emit zero false alarms on clean inputs) covering all 45 scripts. |
| **Tier 3: Skill Trigger & Collision Routing** | `evals/eval_triggers.py` | Evaluates 108+ realistic prompts + hard-negative sibling pairs (`evals/datasets/trigger_benchmark.jsonl`) across all 54 skills for Top-1/Top-3 routing recall, hard-negative rejection, and description collision auditing. |
| **Tier 4: Behavioral Rubric & Paired A/B Gate** | `evals/eval_rubrics.py` | Verifies 20+ binary-checklist golden tasks (`evals/datasets/behavioral_rubrics.jsonl`) separating strong reference outputs from flawed baselines with deterministic graders + paired `compare_eval_runs.py` McNemar harness support. |

---

## License

MIT — see [LICENSE](LICENSE).
