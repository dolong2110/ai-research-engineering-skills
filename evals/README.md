# Plugin Skill Evaluation Suite (4-Tier Quality Harness)

This directory enforces systematic quality gates across **all 54 skills**, **5 subagents**, and **45 helper CLIs** in `ai-research-engineering-skills`.

## Architecture

| Tier | Entrypoint | What It Verifies | Cost / Runtime |
| :--- | :--- | :--- | :--- |
| **1. Contracts** | `evals/eval_contracts.py` | Valid `plugin.json` & YAML frontmatter, `SKILL.md` <= 180 lines (progressive disclosure), zero dead relative links, 100% skill sync in `README.md` + `rules/AGENTS.md`, zero orphaned scripts, 100% Python syntax + `--help`, zero hardcoded user paths, 100% trigger-dataset coverage. | Offline, ~3s |
| **2. Golden Fixtures** | `evals/eval_fixtures.py` | Executes 100% of helper CLI `--self-test` suites plus positive (bug-catching) & negative (zero-false-alarm) behavioral fixtures for all scripts without `--self-test`. | Offline, ~8s |
| **3. Trigger & Collision** | `evals/eval_triggers.py` | Scores 108+ realistic prompts (`evals/datasets/trigger_benchmark.jsonl`) covering every skill for Top-1/Top-3 routing accuracy, hard-negative sibling separation, and pairwise description cosine collision auditing. | Offline, <1s |
| **4. Behavioral Rubrics** | `evals/eval_rubrics.py` | Validates 20 golden end-to-end tasks (`evals/datasets/behavioral_rubrics.jsonl`) with deterministic graders + binary LLM-judge checklists, proving 100% separation between strong outputs and flawed baselines via `compare_eval_runs.py` (McNemar's test). | Offline calibrate (~4s) or live grading |

## Quick Commands

```bash
# Run all 4 tiers (also invoked automatically by ./scripts/run_ci.sh)
python3 scripts/run_evals.py --tier all

# Run a single tier with JSON output
python3 scripts/run_evals.py --tier triggers --json-out /tmp/trigger_eval.json

# Grade live A/B agent outputs (no-skill baseline vs. with-skill candidate)
python3 evals/eval_rubrics.py --mode grade --submissions /tmp/baseline_out.jsonl --export-compare-jsonl /tmp/base_graded.jsonl
python3 evals/eval_rubrics.py --mode grade --submissions /tmp/candidate_out.jsonl --export-compare-jsonl /tmp/cand_graded.jsonl
python3 skills/prompt-and-agent-eval-engineering/scripts/compare_eval_runs.py --baseline /tmp/base_graded.jsonl --candidate /tmp/cand_graded.jsonl
```
