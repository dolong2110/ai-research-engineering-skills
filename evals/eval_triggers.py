#!/usr/bin/env python3
"""Tier 3 Eval: Skill trigger routing accuracy, hard-negative sibling separation,
and pairwise skill-description collision audit across all skills in the plugin.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

# Reuse the stdlib-safe frontmatter parser from Tier 1
sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval_contracts import parse_frontmatter  # noqa: E402

STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "before", "by", "can", "do",
    "for", "from", "how", "i", "if", "in", "into", "is", "it", "its", "me",
    "my", "need", "of", "on", "or", "our", "should", "skill", "that", "the",
    "their", "them", "these", "this", "to", "use", "user", "using", "want",
    "we", "what", "when", "whenever", "where", "which", "with", "would", "you",
    "your",
})

TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Normalize text to lowercase unigrams plus domain-preserving hyphen/underscore parts."""
    tokens = [t for t in TOKEN_RE.findall(text.lower()) if len(t) >= 2 and t not in STOPWORDS]
    # Light suffix normalization so 'reviewing'/'reviews' match 'review', 'tables' matches 'table'
    normalized: list[str] = []
    for tok in tokens:
        stem = tok
        if len(stem) > 5 and stem.endswith("ing"):
            stem = stem[:-3]
        elif len(stem) > 4 and stem.endswith("ies"):
            stem = stem[:-3] + "y"
        elif len(stem) > 4 and stem.endswith("es") and not stem.endswith(("ses", "xes", "zes")):
            stem = stem[:-1]
        elif len(stem) > 4 and stem.endswith("s") and not stem.endswith("ss"):
            stem = stem[:-1]
        normalized.append(stem)
    return normalized


def build_skill_corpus(repo_root: Path) -> dict[str, dict[str, Any]]:
    """Load every skill's frontmatter description and heading tokens."""
    skills: dict[str, dict[str, Any]] = {}
    for skill_md in sorted((repo_root / "skills").glob("*/SKILL.md")):
        name = skill_md.parent.name
        text = skill_md.read_text(encoding="utf-8")
        meta = parse_frontmatter(text)
        desc = str(meta.get("description", "")).strip()
        headings = " ".join(
            re.findall(r"^#{1,3}\s+(.+)$", text, flags=re.MULTILINE)
        )
        # Weight skill name and description highest, matching progressive-disclosure routing.
        name_tokens = tokenize(name.replace("-", " "))
        desc_tokens = tokenize(desc)
        heading_tokens = tokenize(headings)
        skills[name] = {
            "description": desc,
            "desc_tokens": desc_tokens,
            "route_tokens": (name_tokens * 3) + (desc_tokens * 2) + heading_tokens,
        }
    return skills


def compute_idf(docs: dict[str, list[str]]) -> dict[str, float]:
    n_docs = len(docs)
    df: Counter[str] = Counter()
    for tokens in docs.values():
        for tok in set(tokens):
            df[tok] += 1
    return {tok: math.log((n_docs + 1.0) / (freq + 1.0)) + 1.0 for tok, freq in df.items()}


def tfidf_vector(tokens: list[str], idf: dict[str, float]) -> dict[str, float]:
    tf = Counter(tokens)
    vec = {tok: (1.0 + math.log(count)) * idf.get(tok, 1.0) for tok, count in tf.items()}
    norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
    return {k: v / norm for k, v in vec.items()}


def cosine_sim(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b.get(k, 0.0) for k, v in a.items())


def bm25_scores(
    query_tokens: list[str],
    docs: dict[str, list[str]],
    idf: dict[str, float],
    k1: float = 1.5,
    b: float = 0.75,
) -> dict[str, float]:
    avgdl = sum(len(t) for t in docs.values()) / max(len(docs), 1)
    scores: dict[str, float] = {}
    q_counts = Counter(query_tokens)
    for name, tokens in docs.items():
        tf = Counter(tokens)
        dl = len(tokens) or 1
        score = 0.0
        for tok, q_w in q_counts.items():
            f = tf.get(tok, 0)
            if f == 0:
                continue
            denom = f + k1 * (1.0 - b + b * (dl / avgdl))
            score += q_w * idf.get(tok, 1.0) * (f * (k1 + 1.0)) / denom
        scores[name] = score
    return scores


def evaluate_triggers(
    repo_root: Path,
    dataset_path: Path,
    min_top1: float = 0.85,
    min_top3: float = 0.96,
    min_hard_neg_sep: float = 0.90,
    max_collision: float = 0.55,
    export_compare_jsonl: Path | None = None,
) -> dict[str, Any]:
    """Run offline BM25 + TF-IDF trigger routing and pairwise collision evaluation."""
    corpus = build_skill_corpus(repo_root)
    route_docs = {name: info["route_tokens"] for name, info in corpus.items()}
    desc_docs = {name: info["desc_tokens"] for name, info in corpus.items()}

    route_idf = compute_idf(route_docs)
    desc_idf = compute_idf(desc_docs)
    desc_vecs = {name: tfidf_vector(tokens, desc_idf) for name, tokens in desc_docs.items()}

    # 1. Pairwise description collision audit
    skill_names = sorted(corpus.keys())
    collisions: list[dict[str, Any]] = []
    top_pairs: list[dict[str, Any]] = []
    for i, s1 in enumerate(skill_names):
        for s2 in skill_names[i + 1 :]:
            sim = cosine_sim(desc_vecs[s1], desc_vecs[s2])
            pair = {"skill_a": s1, "skill_b": s2, "cosine_similarity": round(sim, 4)}
            top_pairs.append(pair)
            if sim >= max_collision:
                collisions.append(pair)
    top_pairs.sort(key=lambda x: x["cosine_similarity"], reverse=True)
    collisions.sort(key=lambda x: x["cosine_similarity"], reverse=True)

    # 2. Prompt routing benchmark
    rows = [
        json.loads(line)
        for line in dataset_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    top1_hits = 0
    top3_hits = 0
    hard_neg_total = 0
    hard_neg_passed = 0
    misses: list[dict[str, Any]] = []
    hard_neg_failures: list[dict[str, Any]] = []
    compare_rows: list[dict[str, Any]] = []

    for row in rows:
        pid = row["id"]
        prompt = row["prompt"]
        expected = row["expected_skill"]
        category = row.get("category", "general")
        hard_negs = row.get("hard_negative_skills", [])

        q_tokens = tokenize(prompt)
        scores = bm25_scores(q_tokens, route_docs, route_idf)
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        top3 = [name for name, _ in ranked[:3]]
        top1 = top3[0] if top3 else ""

        is_top1 = top1 == expected
        is_top3 = expected in top3
        if is_top1:
            top1_hits += 1
        if is_top3:
            top3_hits += 1
        else:
            misses.append({
                "id": pid,
                "expected": expected,
                "predicted_top3": top3,
                "prompt": prompt,
            })

        exp_score = scores.get(expected, 0.0)
        for neg in hard_negs:
            hard_neg_total += 1
            neg_score = scores.get(neg, 0.0)
            if exp_score > neg_score:
                hard_neg_passed += 1
            else:
                hard_neg_failures.append({
                    "id": pid,
                    "expected": expected,
                    "hard_negative": neg,
                    "expected_score": round(exp_score, 3),
                    "negative_score": round(neg_score, 3),
                    "prompt": prompt,
                })

        compare_rows.append({
            "id": pid,
            "category": category,
            "passed": is_top3,
            "top1_passed": is_top1,
            "expected_skill": expected,
            "predicted_top1": top1,
            "latency_ms": 1.0,
            "cost_usd": 0.0,
        })

    if export_compare_jsonl:
        export_compare_jsonl.parent.mkdir(parents=True, exist_ok=True)
        export_compare_jsonl.write_text(
            "\n".join(json.dumps(r) for r in compare_rows) + "\n",
            encoding="utf-8",
        )

    total = max(len(rows), 1)
    top1_rate = top1_hits / total
    top3_rate = top3_hits / total
    hard_neg_rate = (hard_neg_passed / hard_neg_total) if hard_neg_total else 1.0

    passed = (
        top1_rate >= min_top1
        and top3_rate >= min_top3
        and hard_neg_rate >= min_hard_neg_sep
        and len(collisions) == 0
    )

    return {
        "tier": "triggers",
        "passed": passed,
        "skills_indexed": len(skill_names),
        "prompts_evaluated": len(rows),
        "top1_accuracy": round(top1_rate, 4),
        "top3_recall": round(top3_rate, 4),
        "hard_negative_checks": hard_neg_total,
        "hard_negative_separation": round(hard_neg_rate, 4),
        "thresholds": {
            "min_top1": min_top1,
            "min_top3": min_top3,
            "min_hard_neg_sep": min_hard_neg_sep,
            "max_collision": max_collision,
        },
        "collision_count": len(collisions),
        "collisions": collisions,
        "highest_similarity_pairs": top_pairs[:5],
        "top3_misses": misses[:15],
        "hard_negative_failures": hard_neg_failures[:15],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Tier 3: Evaluate skill trigger routing & description collisions.")
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]), help="Plugin repo root.")
    parser.add_argument(
        "--dataset",
        default=str(Path(__file__).resolve().parent / "datasets/trigger_benchmark.jsonl"),
        help="Path to trigger benchmark JSONL.",
    )
    parser.add_argument("--min-top1", type=float, default=0.85)
    parser.add_argument("--min-top3", type=float, default=0.96)
    parser.add_argument("--min-hard-neg-sep", type=float, default=0.90)
    parser.add_argument("--max-collision", type=float, default=0.55)
    parser.add_argument("--export-compare-jsonl", default=None, help="Write compare_eval_runs.py-compatible JSONL.")
    parser.add_argument("--json-out", default=None, help="Optional JSON summary report path.")
    args = parser.parse_args()

    export_path = Path(args.export_compare_jsonl) if args.export_compare_jsonl else None
    report = evaluate_triggers(
        repo_root=Path(args.repo).resolve(),
        dataset_path=Path(args.dataset).resolve(),
        min_top1=args.min_top1,
        min_top3=args.min_top3,
        min_hard_neg_sep=args.min_hard_neg_sep,
        max_collision=args.max_collision,
        export_compare_jsonl=export_path,
    )

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(
        f"=== Tier 3 Trigger & Collision Eval: {report['prompts_evaluated']} prompts across "
        f"{report['skills_indexed']} skills ==="
    )
    print(
        f"Top-1 Accuracy: {report['top1_accuracy'] * 100:.1f}% (min {args.min_top1 * 100:.0f}%) | "
        f"Top-3 Recall: {report['top3_recall'] * 100:.1f}% (min {args.min_top3 * 100:.0f}%) | "
        f"Hard-Neg Separation: {report['hard_negative_separation'] * 100:.1f}% "
        f"({report['hard_negative_checks']} pairs, min {args.min_hard_neg_sep * 100:.0f}%)"
    )
    print(f"Description Collisions (>= {args.max_collision:.2f}): {report['collision_count']}")
    for pair in report["collisions"][:10]:
        print(f"  - [COLLISION] {pair['skill_a']} <-> {pair['skill_b']} (cos={pair['cosine_similarity']:.3f})")
    for miss in report["top3_misses"][:10]:
        print(f"  - [MISS] {miss['id']}: expected={miss['expected']}, top3={miss['predicted_top3']}")
    for fail in report["hard_negative_failures"][:10]:
        print(
            f"  - [HARD_NEG_FAIL] {fail['id']}: expected={fail['expected']} ({fail['expected_score']}) "
            f"<= neg={fail['hard_negative']} ({fail['negative_score']})"
        )

    if not report["passed"]:
        return 1
    print("[OK] Tier 3 trigger routing and description collision gates passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
