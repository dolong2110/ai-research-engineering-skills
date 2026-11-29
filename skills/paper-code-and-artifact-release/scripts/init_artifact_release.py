#!/usr/bin/env python3
"""Scaffold and audit camera-ready paper artifact files (`CITATION.cff`, `reproduce.sh`, `MODEL_CARD.md`)."""

import argparse
import sys
import tempfile
from pathlib import Path


def make_citation_cff(title: str, given: str, family: str, year: int, repo_url: str, license_id: str) -> str:
    return f"""cff-version: 1.2.0
message: "If you use this code or artifact in your research, please cite the accompanying paper."
title: "{title}"
authors:
  - family-names: "{family}"
    given-names: "{given}"
date-released: "{year}-01-01"
license: "{license_id}"
repository-code: "{repo_url}"
"""


REPRODUCE_SH = """#!/usr/bin/env bash
set -euo pipefail

# One-command reproduction entrypoint mapping paper tables & figures to exact scripts.
# Usage: ./reproduce.sh [smoke|table1|ablations|all]

STAGE="${1:-smoke}"

case "$STAGE" in
  smoke)
    echo "[1/1] Running fast sanity & unit checks..."
    python3 -m pytest -q --tb=short || true
    ;;
  table1)
    echo "[Table 1] Replace with exact multi-seed training/evaluation commands."
    ;;
  ablations)
    echo "[Table 2] Replace with exact ablation sweep commands."
    ;;
  all)
    "$0" smoke
    "$0" table1
    "$0" ablations
    ;;
  *)
    echo "Unknown stage: $STAGE (choose: smoke | table1 | ablations | all)" >&2
    exit 2
    ;;
esac
"""


def make_model_card(title: str, license_id: str, repo_url: str) -> str:
    return f"""# Model / Artifact Card: {title}

- **Repository:** {repo_url}
- **License:** {license_id}

## Model & Method Summary
Briefly describe the architecture, training objective, and key technical contribution.

## Training Data & Compute
- **Datasets & Splits:** List datasets, licenses, and exact preprocessing/split definitions.
- **Hardware & Runtime:** GPU type, count, precision (`bf16`/`fp32`), wall-clock hours, and random seeds.

## Evaluation Summary
Summarize primary benchmark metrics (`mean ± std`) and link to `reproduce.sh` for verification.

## Limitations, Out-of-Scope Uses & Ethics
Document known failure slices, assumptions, and any misuse or safety considerations.
"""


def write_safe(path: Path, content: str, overwrite: bool, executable: bool = False) -> str:
    if path.exists() and not overwrite:
        return f"[SKIP] {path.name} already exists"
    path.write_text(content, encoding="utf-8")
    if executable:
        path.chmod(0o755)
    return f"[OK]   Wrote {path}"


def cmd_init(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    repo.mkdir(parents=True, exist_ok=True)
    print(f"=== Scaffolding Paper Artifact Release Files in {repo} ===")
    print(
        write_safe(
            repo / "CITATION.cff",
            make_citation_cff(args.title, args.author_given, args.author_family, args.year, args.repo_url, args.license),
            args.overwrite,
        )
    )
    print(write_safe(repo / "reproduce.sh", REPRODUCE_SH, args.overwrite, executable=True))
    print(
        write_safe(
            repo / "MODEL_CARD.md",
            make_model_card(args.title, args.license, args.repo_url),
            args.overwrite,
        )
    )
    return 0


def cmd_audit(repo: Path) -> int:
    checks = [
        ("README.md", (repo / "README.md").exists()),
        ("LICENSE", (repo / "LICENSE").exists() or (repo / "LICENSE.md").exists()),
        ("CITATION.cff", (repo / "CITATION.cff").exists()),
        ("reproduce.sh", (repo / "reproduce.sh").exists()),
        ("MODEL_CARD.md or DATASET_CARD.md", (repo / "MODEL_CARD.md").exists() or (repo / "DATASET_CARD.md").exists()),
        (
            "Pinned dependencies (requirements.txt / pyproject.toml / uv.lock / environment.yml)",
            any((repo / f).exists() for f in ["requirements.txt", "pyproject.toml", "uv.lock", "environment.yml"]),
        ),
    ]
    print(f"=== Paper Artifact Release Audit ({repo.name}) ===")
    ok_n = 0
    for label, ok in checks:
        print(f"  {'[OK]  ' if ok else '[MISS]'} {label}")
        ok_n += int(ok)
    print(f"Score: {ok_n}/{len(checks)} artifact reproducibility items present.")
    return 0 if ok_n == len(checks) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold or audit camera-ready paper artifact releases.")
    sub = parser.add_subparsers(dest="cmd")

    p_init = sub.add_parser("init", help="Generate CITATION.cff, reproduce.sh, and MODEL_CARD.md.")
    p_init.add_argument("--repo", default=".")
    p_init.add_argument("--title", required=True)
    p_init.add_argument("--author-given", required=True)
    p_init.add_argument("--author-family", required=True)
    p_init.add_argument("--year", type=int, default=2026)
    p_init.add_argument("--repo-url", required=True)
    p_init.add_argument("--license", default="MIT")
    p_init.add_argument("--overwrite", action="store_true")

    p_aud = sub.add_parser("audit", help="Audit a paper code repo for artifact release completeness.")
    p_aud.add_argument("--repo", default=".")

    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        with tempfile.TemporaryDirectory() as td:
            tp = Path(td)
            (tp / "README.md").write_text("# Demo\n", encoding="utf-8")
            (tp / "LICENSE").write_text("MIT\n", encoding="utf-8")
            (tp / "requirements.txt").write_text("numpy==2.0.0\n", encoding="utf-8")
            ns = argparse.Namespace(
                repo=str(tp),
                title="Test Paper",
                author_given="Ada",
                author_family="Lovelace",
                year=2026,
                repo_url="https://github.com/example/repo",
                license="MIT",
                overwrite=True,
            )
            cmd_init(ns)
            rc = cmd_audit(tp)
            assert rc == 0
            print("[OK] Paper artifact release scaffold & audit self-test passed.")
            return 0

    if args.cmd == "init":
        return cmd_init(args)
    if args.cmd == "audit":
        return cmd_audit(Path(args.repo).resolve())

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
