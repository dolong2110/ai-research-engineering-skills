# Contributing

Contributions, bug fixes, and new improvements are welcome!

## Workflow
1. Fork the repository and create a topic branch from `main`:
   ```bash
   git switch -c feat/short-description
   ```
2. Keep commits focused and follow Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`).
3. Whenever adding or modifying a skill:
   - Keep `SKILL.md` concise (`<= 180` lines) and place bulky guides/templates in `references/` or `resources/`.
   - Register the skill in `README.md`, `rules/AGENTS.md`, and `plugin.json` (skill count).
   - Add `>= 2` trigger prompts (plus hard-negative sibling prompts if adjacent to an existing skill) in `evals/datasets/trigger_benchmark.jsonl`, plus a `--self-test` or golden fixture test in `evals/eval_fixtures.py`.
4. Run all local CI checks and the 4-tier skill evaluation harness before opening a Pull Request:
   ```bash
   ./scripts/run_ci.sh
   ```
5. Open a PR against `main` filling out the PR template and confirming all GitHub Actions checks are green.
