#!/usr/bin/env python3
"""Deduplicate & normalize BibTeX files, preferring peer-reviewed venues over arXiv preprints."""

import argparse
import re
import sys
from pathlib import Path

ENTRY_START_RE = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", re.IGNORECASE)
FIELD_RE = re.compile(
    r"([a-zA-Z_][a-zA-Z0-9_-]*)\s*=\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|\"([^\"]*)\"|(\d+))",
    re.DOTALL,
)
ACRONYMS = [
    "LLM", "LLMs", "NLP", "GNN", "GNNs", "CNN", "RNN", "MLP", "GAN", "VAE", "RAG",
    "RL", "PPO", "GRPO", "DPO", "SAC", "MCTS", "LoRA", "QLoRA", "SAM", "BERT", "GPT",
    "SMILES", "SELFIES", "RDKit", "QSAR", "ADMET", "DFT", "MD", "LOB", "CUDA", "GPU",
    "IEEE", "ACM", "CVPR", "ICLR", "ICML", "NeurIPS", "ACL", "EMNLP", "KDD", "AAAI",
    "E(3)", "SE(3)", "SO(3)", "3D", "2D", "DNA", "RNA", "MS/MS",
]


def parse_bib(text: str) -> list[dict]:
    entries: list[dict] = []
    matches = list(ENTRY_START_RE.finditer(text))
    for i, m in enumerate(matches):
        etype = m.group(1).lower()
        key = m.group(2).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end]
        fields: dict[str, str] = {}
        for fm in FIELD_RE.finditer(body):
            fname = fm.group(1).lower()
            val = fm.group(2) if fm.group(2) is not None else (fm.group(3) if fm.group(3) is not None else fm.group(4) or "")
            fields[fname] = re.sub(r"\s+", " ", val.strip())
        entries.append({"type": etype, "key": key, "fields": fields})
    return entries


def norm_title(title: str) -> str:
    clean = re.sub(r"[{}]", "", title or "").lower()
    return re.sub(r"[^a-z0-9]+", " ", clean).strip()


def is_preprint(entry: dict) -> bool:
    f = entry["fields"]
    venue = f"{f.get('journal', '')} {f.get('booktitle', '')} {f.get('publisher', '')}".lower()
    if "arxiv" in venue or "preprint" in venue or "biorxiv" in venue or "ssrn" in venue:
        return True
    if entry["type"] in {"misc", "unpublished"} and not f.get("booktitle"):
        return True
    return False


def quality_rank(entry: dict) -> tuple[int, int, int]:
    """Higher tuple wins during deduplication: peer-reviewed > DOI/pages > field completeness."""
    f = entry["fields"]
    peer_reviewed = 0 if is_preprint(entry) else 1
    has_doi_or_pages = int(bool(f.get("doi")) or bool(f.get("pages")))
    return (peer_reviewed, has_doi_or_pages, len(f))


def protect_acronyms(title: str) -> str:
    out = title
    for acr in ACRONYMS:
        # Protect standalone acronym not already inside braces
        pat = re.compile(r"(?<!\{)\b" + re.escape(acr) + r"\b(?!\})")
        out = pat.sub("{" + acr + "}", out)
    return out


def format_entry(entry: dict) -> str:
    lines = [f"@{entry['type']}{{{entry['key']},"]
    preferred = ["title", "author", "booktitle", "journal", "year", "volume", "number", "pages", "doi", "url"]
    keys = [k for k in preferred if k in entry["fields"]] + sorted(
        k for k in entry["fields"] if k not in preferred
    )
    for k in keys:
        val = entry["fields"][k]
        if k == "title":
            val = protect_acronyms(val)
        lines.append(f"  {k} = {{{val}}},")
    lines.append("}")
    return "\n".join(lines)


def dedup_entries(entries: list[dict]) -> tuple[list[dict], list[tuple[str, str]]]:
    by_title: dict[str, dict] = {}
    dropped: list[tuple[str, str]] = []
    used_keys: set[str] = set()

    for e in entries:
        nt = norm_title(e["fields"].get("title", "")) or e["key"].lower()
        if nt not in by_title:
            by_title[nt] = e
        else:
            prev = by_title[nt]
            if quality_rank(e) > quality_rank(prev):
                dropped.append((prev["key"], f"replaced by higher-quality {e['key']}"))
                by_title[nt] = e
            else:
                dropped.append((e["key"], f"duplicate of {prev['key']}"))

    result: list[dict] = []
    for nt in sorted(by_title.keys()):
        e = dict(by_title[nt])
        key = e["key"]
        if key in used_keys:
            suffix = 2
            while f"{key}_{suffix}" in used_keys:
                suffix += 1
            e["key"] = f"{key}_{suffix}"
        used_keys.add(e["key"])
        result.append(e)
    return result, dropped


def main() -> int:
    parser = argparse.ArgumentParser(description="Deduplicate and normalize BibTeX bibliographies.")
    parser.add_argument("--inputs", nargs="+", help="One or more input .bib files.")
    parser.add_argument("--out-bib", default=None, help="Optional output cleaned .bib path.")
    parser.add_argument("--out-md", default=None, help="Optional output Markdown literature matrix.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in arXiv vs. conference dedup self-test.")
    args = parser.parse_args()

    if args.self_test:
        sample = """
@article{vaswani2017arxiv,
  title = {Attention is all you need for LLM and NLP},
  author = {Vaswani, Ashish and others},
  journal = {arXiv preprint arXiv:1706.03762},
  year = {2017}
}
@inproceedings{vaswani2017neurips,
  title = {Attention Is All You Need for LLM and NLP},
  author = {Vaswani, Ashish and Shazeer, Noam},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  pages = {5998--6008},
  year = {2017}
}
"""
        parsed = parse_bib(sample)
        cleaned, dropped = dedup_entries(parsed)
        assert len(cleaned) == 1 and cleaned[0]["key"] == "vaswani2017neurips"
        formatted = format_entry(cleaned[0])
        assert "{LLM}" in formatted and "{NLP}" in formatted
        print(f"[OK] BibTeX dedup self-test passed (kept `{cleaned[0]['key']}`, dropped {len(dropped)} preprint duplicate, protected acronyms).")
        return 0

    if not args.inputs:
        parser.error("Provide --inputs <file1.bib ...> or --self-test.")

    all_entries: list[dict] = []
    for p_str in args.inputs:
        p = Path(p_str).resolve()
        if not p.exists():
            print(f"[FAIL] BibTeX file not found: {p}")
            return 1
        all_entries.extend(parse_bib(p.read_text(encoding="utf-8", errors="ignore")))

    cleaned, dropped = dedup_entries(all_entries)
    print(f"=== BibTeX Deduplication & Normalization ===")
    print(f"Input entries : {len(all_entries)} | Kept: {len(cleaned)} | Dropped duplicates: {len(dropped)}")
    for dk, reason in dropped[:15]:
        print(f"  - Dropped `{dk}` ({reason})")

    if args.out_bib:
        out_bib = Path(args.out_bib).resolve()
        out_bib.write_text("\n\n".join(format_entry(e) for e in cleaned) + "\n", encoding="utf-8")
        print(f"[OK] Wrote cleaned BibTeX to {out_bib}")

    if args.out_md:
        lines = [
            "| Key | Year | Venue | Title |",
            "| :--- | :---: | :--- | :--- |",
        ]
        for e in sorted(cleaned, key=lambda x: (x["fields"].get("year", "0000"), x["key"]), reverse=True):
            f = e["fields"]
            venue = f.get("booktitle") or f.get("journal") or e["type"]
            title = re.sub(r"[{}]", "", f.get("title", ""))
            lines.append(f"| `{e['key']}` | {f.get('year', '-')} | {venue} | {title} |")
        out_md = Path(args.out_md).resolve()
        out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"[OK] Wrote Markdown survey table to {out_md}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
