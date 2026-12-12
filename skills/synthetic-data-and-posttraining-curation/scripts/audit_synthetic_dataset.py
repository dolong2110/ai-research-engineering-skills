#!/usr/bin/env python3
"""Audit synthetic SFT, RLVR, and DPO preference JSONL datasets for contamination, duplicates, and bias."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tempfile
from collections import Counter
from typing import Dict, List, Optional, Sequence, Set, Tuple

REFUSAL_RE = re.compile(
    r"\b(as an ai language model|i cannot fulfill this request|i am unable to assist with that)\b",
    re.IGNORECASE,
)


def _norm_tokens(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _ngrams(tokens: Sequence[str], n: int = 5) -> Set[Tuple[str, ...]]:
    if len(tokens) < n:
        return {tuple(tokens)} if tokens else set()
    return {tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def _has_repetition_loop(text: str, window: int = 8, repeats: int = 3) -> bool:
    toks = _norm_tokens(text)
    if len(toks) < window * repeats:
        return False
    counts: Counter[Tuple[str, ...]] = Counter()
    for i in range(0, len(toks) - window + 1, window):
        chunk = tuple(toks[i : i + window])
        counts[chunk] += 1
        if counts[chunk] >= repeats:
            return True
    return False


def audit_dataset(
    rows: Sequence[Dict[str, object]],
    mode: str = "auto",
    eval_prompts: Optional[Sequence[str]] = None,
    ngram_n: int = 5,
    jaccard_threshold: float = 0.5,
    require_pattern: Optional[str] = None,
) -> Dict[str, object]:
    """Audit SFT or preference JSONL rows and return structured diagnostics."""
    if not rows:
        raise ValueError("Dataset is empty.")

    detected_mode = mode
    if mode == "auto":
        first = rows[0]
        detected_mode = "preference" if ("chosen" in first and "rejected" in first) else "sft"

    req_re = re.compile(require_pattern) if require_pattern else None

    seen_prompts: Set[str] = set()
    prompt_grams: List[Set[Tuple[str, ...]]] = []
    exact_dup_prompts = 0
    near_dup_prompts = 0
    empty_responses = 0
    refusal_responses = 0
    repetition_loops = 0
    missing_pattern = 0

    chosen_longer = 0
    len_deltas: List[int] = []
    identical_pairs = 0

    eval_gram_sets = [_ngrams(_norm_tokens(p), ngram_n) for p in (eval_prompts or []) if p.strip()]
    contaminated_rows = 0

    for row in rows:
        prompt = str(row.get("prompt", "")).strip()
        p_norm = " ".join(_norm_tokens(prompt))
        p_grams = _ngrams(_norm_tokens(prompt), ngram_n)

        if p_norm in seen_prompts:
            exact_dup_prompts += 1
        else:
            if p_grams and len(prompt_grams) <= 2000:
                for prev in prompt_grams:
                    union = len(p_grams | prev)
                    if union > 0 and (len(p_grams & prev) / union) >= jaccard_threshold:
                        near_dup_prompts += 1
                        break
            seen_prompts.add(p_norm)
            prompt_grams.append(p_grams)

        if eval_gram_sets and p_grams:
            for eg in eval_gram_sets:
                union = len(p_grams | eg)
                if union > 0 and (len(p_grams & eg) / union) >= jaccard_threshold:
                    contaminated_rows += 1
                    break

        if detected_mode == "preference":
            chosen = str(row.get("chosen", "")).strip()
            rejected = str(row.get("rejected", "")).strip()
            if not chosen or not rejected:
                empty_responses += 1
            if chosen == rejected:
                identical_pairs += 1
            if REFUSAL_RE.search(chosen):
                refusal_responses += 1
            if _has_repetition_loop(chosen):
                repetition_loops += 1
            if req_re and not req_re.search(chosen):
                missing_pattern += 1
            delta = len(chosen.split()) - len(rejected.split())
            len_deltas.append(delta)
            if delta > 0:
                chosen_longer += 1
        else:
            resp = str(row.get("response", row.get("completion", ""))).strip()
            if not resp:
                empty_responses += 1
            if REFUSAL_RE.search(resp):
                refusal_responses += 1
            if _has_repetition_loop(resp):
                repetition_loops += 1
            if req_re and not req_re.search(resp):
                missing_pattern += 1

    n = len(rows)
    out: Dict[str, object] = {
        "mode": detected_mode,
        "n": n,
        "exact_dup_prompts": exact_dup_prompts,
        "near_dup_prompts": near_dup_prompts,
        "contaminated_rows": contaminated_rows,
        "empty_responses": empty_responses,
        "refusal_responses": refusal_responses,
        "repetition_loops": repetition_loops,
        "missing_pattern": missing_pattern,
    }
    if detected_mode == "preference":
        out["identical_pairs"] = identical_pairs
        out["chosen_longer_ratio"] = chosen_longer / n
        out["mean_word_delta"] = sum(len_deltas) / n
    return out


def _load_jsonl(path: pathlib.Path) -> List[Dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        dpo_path = pathlib.Path(tmp) / "dpo.jsonl"
        eval_path = pathlib.Path(tmp) / "eval.jsonl"
        dpo_rows = [
            {"prompt": "Solve 2x + 3 = 7 for x carefully.", "chosen": "Subtract 3 to get 2x = 4 so \\boxed{2}.", "rejected": "2"},
            {"prompt": "Solve 2x + 3 = 7 for x carefully.", "chosen": "Detailed steps leading clearly to \\boxed{2}.", "rejected": "x=3"},
            {"prompt": "Prove sqrt(2) is irrational step by step.", "chosen": "Assume p/q in lowest terms so \\boxed{QED}.", "rejected": "obvious"},
            {"prompt": "What is the derivative of sin(x) with respect to x?", "chosen": "The derivative of sin(x) is \\boxed{\\cos(x)}.", "rejected": "cos"},
        ]
        eval_rows = [{"prompt": "Prove sqrt(2) is irrational step by step."}]
        dpo_path.write_text("\n".join(json.dumps(r) for r in dpo_rows) + "\n", encoding="utf-8")
        eval_path.write_text("\n".join(json.dumps(r) for r in eval_rows) + "\n", encoding="utf-8")

        report = audit_dataset(
            dpo_rows,
            mode="preference",
            eval_prompts=[str(r["prompt"]) for r in eval_rows],
            require_pattern=r"\\boxed\{",
        )
        assert report["exact_dup_prompts"] == 1
        assert report["contaminated_rows"] == 1
        assert report["missing_pattern"] == 0
        assert float(report["chosen_longer_ratio"]) > 0.75

    print("[OK] audit_synthetic_dataset.py self-test passed (duplicates + contamination + DPO length-bias detection).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit synthetic SFT/RLVR/DPO JSONL datasets.")
    parser.add_argument("--input", help="Path to training JSONL file.")
    parser.add_argument("--eval-file", default=None, help="Optional eval JSONL/text file for contamination screening.")
    parser.add_argument("--mode", choices=["auto", "sft", "preference"], default="auto")
    parser.add_argument("--ngram-n", type=int, default=5, help="Word n-gram size for overlap checks.")
    parser.add_argument("--jaccard-threshold", type=float, default=0.5, help="Jaccard threshold for near-dup/contamination.")
    parser.add_argument("--require-pattern", default=None, help="Optional regex required in response/chosen text.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in deterministic verification tests.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.input:
        parser.error("--input is required unless --self-test is set.")

    rows = _load_jsonl(pathlib.Path(args.input))
    eval_prompts: List[str] = []
    if args.eval_file:
        ep = pathlib.Path(args.eval_file)
        for line in ep.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("{"):
                obj = json.loads(line)
                eval_prompts.append(str(obj.get("prompt", obj.get("question", obj.get("input", "")))))
            else:
                eval_prompts.append(line)

    rep = audit_dataset(
        rows,
        mode=args.mode,
        eval_prompts=eval_prompts or None,
        ngram_n=args.ngram_n,
        jaccard_threshold=args.jaccard_threshold,
        require_pattern=args.require_pattern,
    )

    print(f"=== Synthetic & Post-Training Dataset Audit ({rep['n']} rows, mode={rep['mode']}) ===")
    print(f"Prompt Deduplication : exact_dups={rep['exact_dup_prompts']} | near_dups={rep['near_dup_prompts']}")
    print(f"Response Hygiene     : empty={rep['empty_responses']} | refusals={rep['refusal_responses']} | rep_loops={rep['repetition_loops']}")
    if args.require_pattern:
        print(f"Format Compliance    : missing required pattern = {rep['missing_pattern']}")
    if eval_prompts:
        print(f"Eval Decontamination : {rep['contaminated_rows']} training prompt(s) overlap held-out eval set")

    fail = False
    if int(rep["contaminated_rows"]) > 0:
        print("[FAIL] Benchmark contamination detected — remove overlapping prompts before training!")
        fail = True
    if rep["mode"] == "preference":
        ratio = float(rep["chosen_longer_ratio"])
        delta = float(rep["mean_word_delta"])
        print(f"Preference Balance   : chosen_longer={ratio * 100:.1f}% | mean_word_delta={delta:+.1f} | identical_pairs={rep['identical_pairs']}")
        if ratio > 0.65 or ratio < 0.35:
            print("[WARN] Strong DPO length bias detected — consider length-balanced sampling or SimPO length normalization.")
        if int(rep["identical_pairs"]) > 0:
            print("[WARN] Found identical chosen/rejected pairs with zero preference signal.")
    if int(rep["empty_responses"]) > 0:
        print("[WARN] Empty responses found — drop before training.")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
