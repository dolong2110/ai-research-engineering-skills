---
name: multimodal-vision-and-generative-ai
description: >-
  Design, train, and rigorously evaluate Computer Vision, Vision-Language Models
  (VLMs), Diffusion / Flow-Matching, and Video/Audio/3D generative systems.
  Enforces visual-grounding & blind-ablation hallucination audits (POPE/CHAIR),
  matched image-token and NFE/CFG Pareto sweeps, resolution-shortcut guards, and
  human/perceptual metric parity. Use when working on CV, VLM, diffusion,
  flow-matching, or multimodal generative AI research.
---

# Multimodal, Vision & Generative AI Research

Use this skill to enforce CVPR / ICCV / ECCV / NeurIPS / ICLR empirical rigor across Vision-Language Models (VLMs), Diffusion & Flow-Matching models, and multimodal generative benchmarks.

## 1. Vision-Language Model (VLM) Rigor & Hallucination Controls

1. **Mandatory Blind (Text-Only) Baseline Ablation**:
   - Many VQA/multimodal benchmarks can be solved >50% via LLM language priors alone. Always report **Image + Text** alongside **Blank/No-Image (Text-Only)** performance so reviewers can verify genuine visual grounding gain ($\Delta_{\text{vis}}$).
2. **Object & Attribute Hallucination Audits**:
   - Report both **accuracy** and **Yes-ratio / precision-recall F1** on adversarial negative splits (POPE / CHAIR-style absent-object queries) to detect models that inflate accuracy by answering "Yes" indiscriminately.
3. **Visual Token & Resolution Budget Parity**:
   - Report exact **input resolution**, **dynamic tiling / cropping policy**, and **visual tokens per image** alongside inference FLOPs/latency—never compare a 2,048-visual-token high-res tile setup against a 256-token baseline without a matched-token point.
4. **Cross-Split Visual & Duplicate Leakage Checks**:
   - Deduplicate images across train/val/test using perceptual hashes (`pHash` / CLIP cosine similarity > 0.98), not exact SHA-256 bytes (re-encoded JPEGs and crops evade byte hashing).

## 2. Diffusion, Flow-Matching & Video/3D Generative Evaluation

1. **Classifier-Free Guidance (CFG) & NFE Pareto Curves**:
   - Never compare single hand-picked CFG scales across models! Sweep CFG weight $w$ and **Number of Function Evaluations (NFE)** to plot the full **FID / FVD vs. CLIPScore / Recall Pareto frontier** at matched sampling compute.
2. **Standardized Metric Backbones & Sample Counts**:
   - State exact sample count ($N=10\text{k}$ vs. $N=50\text{k}$ for FID—FID is strongly sample-size biased!), exact reference split, and feature extractor (`Inception-v3`, `DINOv2`, `Clean-FID`) to guarantee apples-to-apples comparisons.
3. **Memorization & Diversity Diagnostics**:
   - Report **Precision vs. Recall** (or Density & Coverage) and nearest-neighbor LPIPS/CLIP similarity against training images to verify the generator is not memorizing training templates.

## 3. Multimodal Hallucination & Pareto Audit CLI

Run [multimodal_eval_audit.py](./scripts/multimodal_eval_audit.py) to audit VLM grounding/hallucination JSONL logs or extract the non-dominated Pareto frontier from CFG/NFE/token-budget sweep CSVs:

```bash
# Audit VLM binary grounding / POPE-style predictions (with optional blind_pred)
python3 skills/multimodal-vision-and-generative-ai/scripts/multimodal_eval_audit.py hallucination \
  --input runs/vlm_pope.jsonl

# Extract non-dominated CFG/NFE Pareto frontier (e.g., minimize FID, maximize CLIPScore)
python3 skills/multimodal-vision-and-generative-ai/scripts/multimodal_eval_audit.py pareto \
  --input runs/cfg_sweep.csv --x-col fid --x-dir min --y-col clip_score --y-dir max

# Self-test the CLI
python3 skills/multimodal-vision-and-generative-ai/scripts/multimodal_eval_audit.py --self-test
```
