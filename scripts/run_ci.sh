#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

PYTHON_BIN="${PYTHON_BIN:-python3}"

echo "=== 1/5 GitHub Repo Readiness Audit ==="
"$PYTHON_BIN" -B skills/github-repo-and-collaboration/scripts/init_github_repo.py audit --repo .

echo ""
echo "=== 2/5 GitHub Actions Workflow Lint ==="
"$PYTHON_BIN" -B skills/github-actions-cicd/scripts/lint_workflows.py --repo .

echo ""
echo "=== 3/5 Python & ML Static Code Audit (skills + evals + scripts) ==="
"$PYTHON_BIN" -B skills/python-ml-engineering/scripts/ml_code_check.py --path skills evals scripts/run_evals.py

echo ""
echo "=== 4/5 Security & Production Readiness Scan (skills + evals + scripts) ==="
"$PYTHON_BIN" -B skills/security-and-production-ops/scripts/security_static_scan.py --path skills evals scripts/run_evals.py

echo ""
echo "=== 5/5 4-Tier Skill Evaluation Suite (Contracts, 45-CLI Fixtures, 120-Prompt Triggers & Collisions, 20 Behavioral Rubrics) ==="
"$PYTHON_BIN" -B scripts/run_evals.py --tier all

echo ""
echo "ALL LOCAL CI & 4-TIER SKILL EVAL CHECKS PASSED."
