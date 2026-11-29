---
name: paper-code-and-artifact-release
description: >-
  Prepare camera-ready open-source research code, model weights, and dataset
  releases for top-tier conference Artifact Evaluation, PapersWithCode, GitHub,
  and HuggingFace Hub. Generates `CITATION.cff`, `reproduce.sh` (mapping exact
  paper tables/figures to CLI commands), `MODEL_CARD.md`, and checks anonymous-to-public
  reproducibility readiness. Use this skill when releasing code or artifacts for a paper.
---

# Paper Code, Model & Reproducibility Artifact Release

Clean, one-command reproducible paper repositories earn higher citations, pass Artifact Evaluation badges (ACM/IEEE/NeurIPS/ICLR), and prevent broken-code emails 6 months after publication.

## 1. One-Command Artifact Scaffold & Readiness Audit

Run [init_artifact_release.py](./scripts/init_artifact_release.py) in any paper code repository to scaffold `CITATION.cff` (which enables GitHub's built-in **"Cite this repository"** sidebar widget!), `reproduce.sh`, and `MODEL_CARD.md`, or audit release readiness:

```bash
python3 skills/paper-code-and-artifact-release/scripts/init_artifact_release.py init \
  --repo . \
  --title "Your Paper Title" \
  --author-given "First" \
  --author-family "Last" \
  --year 2026 \
  --repo-url "https://github.com/<user>/<repo>"

python3 skills/paper-code-and-artifact-release/scripts/init_artifact_release.py audit --repo .
```

## 2. Camera-Ready Code Release Checklist

1. **Table-to-Command Traceability**: Every main table (`Table 1`, `Table 2`) and key figure in the paper maps to an exact reproducible command inside `reproduce.sh` and `README.md` (with fixed seeds and expected hardware/runtime!).
2. **Environment Lock**: Ship pinned dependencies (`uv.lock`, `environment.yml`, or `requirements.txt` + `Dockerfile` via `containers-docker-and-packaging`), never an unpinned `pip install torch` that breaks a year later.
3. **Checkpoint & Dataset Cards**: Document training data licenses, intended vs. out-of-scope uses, known failure modes, and SHA-256 hashes for hosted weights (HuggingFace Hub / Zenodo DOI for archival citation).
4. **Clean History & Security Gate**: Run `git-and-code-review/scripts/pre_commit_hygiene.py` and `security-and-production-ops/scripts/security_static_scan.py` to confirm zero `.env` keys, zero private paths, and zero leftover anonymous-review hacks before making the repository public!
