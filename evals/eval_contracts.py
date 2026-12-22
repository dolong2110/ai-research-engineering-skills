#!/usr/bin/env python3
"""Tier 1 Eval: Structural, progressive-disclosure, doc-sync, link-integrity,
and CLI contract validator across every skill, subagent, and helper script.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ALLOWED_MANIFEST_FIELDS = frozenset({
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "suggestedPrompts",
    "author",
    "homepage",
    "repository",
    "disabled",
})

MAX_SKILL_LINES = 180
MIN_DESC_CHARS = 50
MAX_DESC_CHARS = 700
MD_LINK_RE = re.compile(r"\[[^\]]+\]\((\./[^)#\s]+)\)")
TRIGGER_CUE_RE = re.compile(
    r"\b(?:use(?:\s+this\s+skill)?\s+(?:when|for|before|whenever)|whenever|triggers?\s+when)\b",
    re.IGNORECASE,
)
FORBIDDEN_LOCAL_PATH_RE = re.compile(r"(?:/Users/[A-Za-z0-9_.-]+/|/home/[A-Za-z0-9_.-]+/|C:\\\\Users\\\\[A-Za-z0-9_.-]+\\\\)")


def parse_frontmatter(text: str) -> dict[str, Any]:
    """Parse YAML frontmatter using PyYAML if available, falling back to a strict stdlib parser."""
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("Missing YAML frontmatter delimiters (`---`).")
    raw_fm = parts[1].strip()
    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(raw_fm)
        if not isinstance(loaded, dict):
            raise ValueError("Frontmatter did not parse as a YAML mapping.")
        return loaded
    except ModuleNotFoundError:
        return _parse_simple_yaml_mapping(raw_fm)


def _parse_simple_yaml_mapping(raw_fm: str) -> dict[str, Any]:
    """Minimal stdlib YAML frontmatter parser supporting scalars, booleans, inline lists, and folded blocks."""
    result: dict[str, Any] = {}
    lines = raw_fm.splitlines()
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if not line.strip() or line.lstrip().startswith("#"):
            idx += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not m:
            idx += 1
            continue
        key, val = m.group(1), m.group(2).strip()
        if val in {">-", ">", "|", "|-"}:
            block_lines: list[str] = []
            idx += 1
            while idx < len(lines) and (lines[idx].startswith("  ") or not lines[idx].strip()):
                block_lines.append(lines[idx].strip())
                idx += 1
            result[key] = " ".join(x for x in block_lines if x)
            continue
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            result[key] = [x.strip().strip("'\"") for x in inner.split(",") if x.strip()]
        elif val.lower() == "true":
            result[key] = True
        elif val.lower() == "false":
            result[key] = False
        else:
            result[key] = val.strip("'\"")
        idx += 1
    return result


def check_contracts(repo_root: Path, run_help: bool = True) -> dict[str, Any]:
    """Run all Tier 1 structural, doc-sync, link-integrity, and CLI contract checks."""
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Validate plugin.json
    manifest_path = repo_root / "plugin.json"
    if not manifest_path.exists():
        errors.append("Missing plugin.json at repository root.")
        manifest: dict[str, Any] = {}
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        unknown = set(manifest.keys()) - ALLOWED_MANIFEST_FIELDS
        if unknown:
            errors.append(f"Unknown plugin.json fields: {sorted(unknown)}")
        for required in ("name", "description", "version"):
            if not manifest.get(required):
                errors.append(f"plugin.json missing required field '{required}'.")

    # 2. Discover skills, subagents, README, rules/AGENTS.md
    skill_files = sorted((repo_root / "skills").glob("*/SKILL.md"))
    if not skill_files:
        errors.append("No skills/*/SKILL.md files found.")
    skill_names = [p.parent.name for p in skill_files]

    readme_text = (repo_root / "README.md").read_text(encoding="utf-8") if (repo_root / "README.md").exists() else ""
    rules_text = (repo_root / "rules/AGENTS.md").read_text(encoding="utf-8") if (repo_root / "rules/AGENTS.md").exists() else ""

    # Verify reported skill counts match reality
    expected_count = len(skill_files)
    for label, text in (("plugin.json description", manifest.get("description", "")), ("README.md", readme_text), ("rules/AGENTS.md", rules_text)):
        if f"{expected_count}" not in text:
            errors.append(f"Skill count sync error: actual skill count is {expected_count}, not reflected in {label}.")

    # 3. Validate each skill
    scripts_checked = 0
    scripts_help_passed = 0
    scripts_help_skipped_optional_dep = 0
    seen_names: set[str] = set()

    for skill_md in skill_files:
        skill_dir = skill_md.parent
        dir_name = skill_dir.name
        text = skill_md.read_text(encoding="utf-8")
        line_count = len(text.splitlines())

        try:
            meta = parse_frontmatter(text)
        except Exception as exc:
            errors.append(f"{dir_name}: invalid frontmatter ({exc})")
            continue

        fm_name = meta.get("name")
        desc = str(meta.get("description", "")).strip()
        if fm_name != dir_name:
            errors.append(f"{dir_name}: frontmatter name '{fm_name}' != directory name '{dir_name}'.")
        if dir_name in seen_names:
            errors.append(f"Duplicate skill name: {dir_name}")
        seen_names.add(dir_name)

        if len(desc) < MIN_DESC_CHARS:
            errors.append(f"{dir_name}: description too short ({len(desc)} < {MIN_DESC_CHARS} chars).")
        if len(desc) > MAX_DESC_CHARS:
            warnings.append(f"{dir_name}: description verbose ({len(desc)} > {MAX_DESC_CHARS} chars).")
        if not TRIGGER_CUE_RE.search(desc):
            warnings.append(f"{dir_name}: description lacks explicit trigger cue ('Use this skill when...').")

        if line_count > MAX_SKILL_LINES:
            errors.append(
                f"{dir_name}: SKILL.md exceeds progressive-disclosure limit ({line_count} > {MAX_SKILL_LINES} lines)."
            )

        # Doc-sync: every skill must be registered in README.md and rules/AGENTS.md
        if f"`{dir_name}`" not in readme_text:
            errors.append(f"{dir_name}: missing from README.md skill inventory.")
        if f"`{dir_name}`" not in rules_text:
            errors.append(f"{dir_name}: missing from rules/AGENTS.md skill routing guide.")

        # Relative link integrity inside SKILL.md
        for match in MD_LINK_RE.finditer(text):
            rel_target = match.group(1)
            resolved = (skill_dir / rel_target).resolve()
            if not resolved.exists():
                errors.append(f"{dir_name}: broken relative link '{rel_target}' in SKILL.md.")

        # Hardcoded personal paths check across skill text files (ignore regex pattern definitions)
        for text_file in skill_dir.rglob("*"):
            if text_file.is_file() and text_file.suffix in {".md", ".py", ".yaml", ".yml", ".json", ".sh"}:
                for line in text_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                    if "re.compile(" in line:
                        continue
                    if FORBIDDEN_LOCAL_PATH_RE.search(line):
                        errors.append(f"{text_file.relative_to(repo_root)}: contains hardcoded local user path.")
                        break

        # Script inventory, undocumented-script check, py_compile, and --help check
        scripts = sorted((skill_dir / "scripts").glob("*.py")) if (skill_dir / "scripts").exists() else []
        for script_path in scripts:
            scripts_checked += 1
            if script_path.name not in text:
                errors.append(f"{dir_name}: script '{script_path.name}' exists on disk but is not referenced in SKILL.md.")

            try:
                source_code = script_path.read_text(encoding="utf-8")
                ast.parse(source_code, filename=str(script_path))
                compile(source_code, str(script_path), "exec")
            except SyntaxError as exc:
                errors.append(f"{script_path.relative_to(repo_root)}: syntax error ({exc}).")
                continue

            if run_help:
                proc = subprocess.run(
                    [sys.executable, "-B", str(script_path), "--help"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                if proc.returncode == 0:
                    scripts_help_passed += 1
                elif "ModuleNotFoundError" in proc.stderr:
                    scripts_help_skipped_optional_dep += 1
                    warnings.append(
                        f"{script_path.relative_to(repo_root)}: --help skipped (optional dependency missing in current env)."
                    )
                else:
                    errors.append(
                        f"{script_path.relative_to(repo_root)}: --help failed (rc={proc.returncode}): {proc.stderr.strip()[:160]}"
                    )

    # 4. Validate subagents
    agent_files = sorted((repo_root / "agents").glob("*.md"))
    for agent_md in agent_files:
        try:
            meta = parse_frontmatter(agent_md.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"agents/{agent_md.name}: invalid frontmatter ({exc})")
            continue
        if meta.get("name") != agent_md.stem:
            errors.append(f"agents/{agent_md.name}: name '{meta.get('name')}' != stem '{agent_md.stem}'.")
        if meta.get("subagent") is not True or meta.get("mainAgent") is not False:
            errors.append(f"agents/{agent_md.name}: must set subagent: true and mainAgent: false.")
        if f"`{agent_md.stem}`" not in readme_text or f"`{agent_md.stem}`" not in rules_text:
            errors.append(f"agents/{agent_md.name}: missing from README.md or rules/AGENTS.md.")

    # 5. Verify trigger benchmark covers 100% of skills
    trigger_path = repo_root / "evals/datasets/trigger_benchmark.jsonl"
    if trigger_path.exists():
        covered_skills: set[str] = set()
        for raw_line in trigger_path.read_text(encoding="utf-8").splitlines():
            if not raw_line.strip():
                continue
            row = json.loads(raw_line)
            if row.get("expected_skill"):
                covered_skills.add(row["expected_skill"])
        uncovered = sorted(set(skill_names) - covered_skills)
        if uncovered:
            errors.append(f"evals/datasets/trigger_benchmark.jsonl missing coverage for {len(uncovered)} skill(s): {uncovered[:10]}")
        stale = sorted(covered_skills - set(skill_names))
        if stale:
            errors.append(f"evals/datasets/trigger_benchmark.jsonl references unknown skill(s): {stale}")

    return {
        "tier": "contracts",
        "passed": len(errors) == 0,
        "skills_count": len(skill_files),
        "agents_count": len(agent_files),
        "scripts_checked": scripts_checked,
        "scripts_help_passed": scripts_help_passed,
        "scripts_help_skipped_optional_dep": scripts_help_skipped_optional_dep,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Tier 1: Validate plugin skill/agent/script contracts.")
    parser.add_argument(
        "--repo",
        default=str(Path(__file__).resolve().parents[1]),
        help="Path to plugin repository root.",
    )
    parser.add_argument("--no-help-check", action="store_true", help="Skip running --help on every script.")
    parser.add_argument("--json-out", default=None, help="Optional JSON report path.")
    args = parser.parse_args()

    report = check_contracts(Path(args.repo).resolve(), run_help=not args.no_help_check)
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(
        f"=== Tier 1 Contracts Eval: {report['skills_count']} skills, "
        f"{report['agents_count']} agents, {report['scripts_checked']} scripts ==="
    )
    print(
        f"CLI --help passed: {report['scripts_help_passed']}/{report['scripts_checked']} "
        f"(optional-dep skipped: {report['scripts_help_skipped_optional_dep']})"
    )
    if report["warnings"]:
        print(f"Warnings ({report['warning_count']}):")
        for w in report["warnings"][:15]:
            print(f"  - [WARN] {w}")
    if report["errors"]:
        print(f"Errors ({report['error_count']}):")
        for e in report["errors"]:
            print(f"  - [FAIL] {e}")
        return 1

    print("[OK] Tier 1 contracts passed with 0 errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
