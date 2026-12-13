#!/usr/bin/env python3
"""Validate a canonical master career profile (YAML/JSON) and compile role-tailored LaTeX, Markdown, or JSON Resume outputs."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tempfile
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
TEMPLATE_PATH = SCRIPT_DIR.parent / "resources" / "career_profile_template.yaml"

METRIC_RE = re.compile(
    r"(?:\b\d+(?:\.\d+)?\s*(?:%|x|×|ms|us|µs|ns|s|sec|min|hr|hrs|k|m|b|kb|mb|gb|tb|gib|bps|qps|rps|tok/s|fps)\b"
    r"|\$\s*\d+(?:[.,]\d+)?[kmb]?"
    r"|\b\d+(?:,\d{3})+\b"
    r"|\b\d+(?:\.\d+)?\s*(?:million|billion|thousand|percent|fold|gpus?|nodes?|users?|teams?|benchmarks?|hours?|minutes?)\b)",
    re.IGNORECASE,
)
PLACEHOLDER_RE = re.compile(r"YOUR_FULL_NAME|email@example\.com|\b(?:TODO|TBD|FIXME|XXX)\b|\[METRIC[^\]]*\]", re.IGNORECASE)


def load_profile(path: pathlib.Path) -> Dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        data = json.loads(raw)
    else:
        if yaml is None:
            raise RuntimeError("PyYAML is required to load .yaml profiles (or provide a .json profile).")
        data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        raise ValueError("Master career profile must be a YAML/JSON mapping.")
    return data


def latex_escape(text: str) -> str:
    """Escape LaTeX special characters safely while preserving clean ASCII typography."""
    replacements = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    ]
    out = str(text)
    for src, dst in replacements:
        out = out.replace(src, dst)
    # Convert ASCII arrow "->" to LaTeX arrow cleanly after escaping
    out = out.replace("->", r"$\rightarrow$")
    return out


def _extract_keywords(text: str) -> Set[str]:
    return {t for t in re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{1,28}", text.lower()) if len(t) >= 2}


def validate_profile(profile: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Return (errors, warnings) for schema completeness, placeholders, and metric coverage."""
    errors: List[str] = []
    warnings: List[str] = []

    basics = profile.get("basics")
    if not isinstance(basics, dict) or not basics.get("name") or not basics.get("email"):
        errors.append("`basics` must include at least `name` and `email`.")

    if not profile.get("education") and not profile.get("experience"):
        errors.append("Profile must include at least one `education` or `experience` entry.")

    seen_ids: Set[str] = set()
    total_bullets = 0
    quantified_bullets = 0

    for section in ("experience", "projects"):
        items = profile.get(section, [])
        if not isinstance(items, list):
            errors.append(f"`{section}` must be a list.")
            continue
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                errors.append(f"`{section}[{idx}]` must be a mapping.")
                continue
            eid = str(item.get("id", "")).strip()
            if eid:
                if eid in seen_ids:
                    errors.append(f"Duplicate entry id `{eid}`.")
                seen_ids.add(eid)
            for b in item.get("bullets", []):
                b_txt = str(b.get("text", "") if isinstance(b, dict) else b).strip()
                if not b_txt:
                    errors.append(f"Empty bullet in `{section}[{idx}]`.")
                    continue
                total_bullets += 1
                if METRIC_RE.search(b_txt):
                    quantified_bullets += 1
                if isinstance(b, dict) and not b.get("tags"):
                    warnings.append(f"Bullet in `{eid or section}` has no role `tags`.")

    serialized = json.dumps(profile)
    for m in PLACEHOLDER_RE.finditer(serialized):
        warnings.append(f"Unfilled placeholder detected: `{m.group(0)}`.")

    if total_bullets > 0 and (quantified_bullets / total_bullets) < 0.7:
        warnings.append(
            f"Only {quantified_bullets}/{total_bullets} bullets ({quantified_bullets / total_bullets * 100:.0f}%) contain quantified metrics (target >= 70%)."
        )
    return errors, warnings


def _score_item(
    text: str,
    tags: Sequence[str],
    impact: float,
    role: str,
    jd_keywords: Set[str],
) -> float:
    tag_set = {str(t).lower() for t in tags}
    role_l = role.lower()
    role_match = 1.0 if (role_l in tag_set or role_l == "all") else 0.0
    jd_overlap = 0.0
    if jd_keywords:
        toks = _extract_keywords(text)
        jd_overlap = min(5.0, float(len(toks & jd_keywords)))
    return 3.0 * role_match + 1.5 * jd_overlap + 0.5 * float(impact)


def project_profile(
    profile: Dict[str, Any],
    role: str,
    jd_text: Optional[str] = None,
    max_bullets: int = 3,
    max_projects: int = 2,
    max_pubs: int = 4,
) -> Tuple[Dict[str, Any], Dict[str, int]]:
    """Select the highest-relevance subset of entries for a target role without modifying facts."""
    is_academic = role.lower() == "academic"
    jd_kw = _extract_keywords(jd_text) if jd_text else set()

    selected_exp: List[Dict[str, Any]] = []
    total_b = kept_b = 0
    for exp in profile.get("experience", []):
        exp_tags = exp.get("tags", [])
        raw_bullets = exp.get("bullets", [])
        total_b += len(raw_bullets)
        scored_b = []
        for i, b in enumerate(raw_bullets):
            b_txt = str(b.get("text", "") if isinstance(b, dict) else b)
            b_tags = b.get("tags", exp_tags) if isinstance(b, dict) else exp_tags
            b_imp = float(b.get("impact", 3)) if isinstance(b, dict) else 3.0
            sc = _score_item(b_txt, b_tags, b_imp, role, jd_kw)
            scored_b.append((sc, i, b_txt))
        scored_b.sort(key=lambda t: (-t[0], t[1]))
        chosen = scored_b if is_academic else scored_b[:max_bullets]
        chosen.sort(key=lambda t: t[1])  # preserve author's chronological/logical bullet order
        kept_b += len(chosen)
        exp_copy = dict(exp)
        exp_copy["selected_bullets"] = [c[2] for c in chosen]
        selected_exp.append(exp_copy)

    raw_projects = profile.get("projects", [])
    scored_proj = []
    for i, proj in enumerate(raw_projects):
        p_tags = proj.get("tags", [])
        p_imp = float(proj.get("impact", 3))
        p_blob = " ".join(
            [str(proj.get("name", "")), " ".join(proj.get("stack", []))]
            + [str(b.get("text", "") if isinstance(b, dict) else b) for b in proj.get("bullets", [])]
        )
        sc = _score_item(p_blob, p_tags, p_imp, role, jd_kw)
        scored_proj.append((sc, i, proj))
    scored_proj.sort(key=lambda t: (-t[0], t[1]))
    chosen_proj = scored_proj if is_academic else scored_proj[:max_projects]
    selected_projects: List[Dict[str, Any]] = []
    for _, _, proj in chosen_proj:
        p_copy = dict(proj)
        p_copy["selected_bullets"] = [
            str(b.get("text", "") if isinstance(b, dict) else b)
            for b in proj.get("bullets", [])[: (99 if is_academic else 2)]
        ]
        selected_projects.append(p_copy)

    raw_pubs = profile.get("publications", [])
    scored_pubs = []
    for i, pub in enumerate(raw_pubs):
        pub_blob = f"{pub.get('title', '')} {pub.get('venue', '')}"
        sc = _score_item(pub_blob, pub.get("tags", []), float(pub.get("impact", 4)), role, jd_kw)
        scored_pubs.append((sc, i, pub))
    scored_pubs.sort(key=lambda t: (-t[0], -int(t[2].get("year", 0)), t[1]))
    selected_pubs = [p for _, _, p in (scored_pubs if is_academic else scored_pubs[:max_pubs])]

    projected = {
        "basics": profile.get("basics", {}),
        "education": profile.get("education", []),
        "experience": selected_exp,
        "publications": selected_pubs,
        "projects": selected_projects,
        "skills": profile.get("skills", {}),
        "awards": profile.get("awards", []) if is_academic else [],
        "service": profile.get("service", []) if is_academic else [],
    }
    stats = {
        "total_bullets": total_b,
        "selected_bullets": kept_b,
        "total_projects": len(raw_projects),
        "selected_projects": len(selected_projects),
        "total_pubs": len(raw_pubs),
        "selected_pubs": len(selected_pubs),
    }
    return projected, stats


def render_latex(projected: Dict[str, Any], role: str) -> str:
    """Render projected profile into an ATS-safe single-column LaTeX resume or academic CV."""
    b = projected["basics"]
    name = latex_escape(b.get("name", ""))
    is_academic = role.lower() == "academic"

    contact_parts: List[str] = []
    if b.get("location"):
        contact_parts.append(latex_escape(b["location"]))
    if b.get("email"):
        em = str(b["email"])
        contact_parts.append(f"\\href{{mailto:{em}}}{{{latex_escape(em)}}}")
    for key, label in (("github", "GitHub"), ("linkedin", "LinkedIn"), ("scholar", "Google Scholar"), ("website", "Web")):
        if b.get(key):
            contact_parts.append(f"\\href{{{b[key]}}}{{{label}}}")
    contact_line = " $|$ ".join(contact_parts)

    lines: List[str] = [
        f"% Generated from master career profile (target role: {role})",
        r"\documentclass[letterpaper,10.5pt]{article}",
        r"\usepackage[margin=0.6in]{geometry}" if not is_academic else r"\usepackage[margin=0.75in]{geometry}",
        r"\usepackage{titlesec}",
        r"\usepackage{enumitem}",
        r"\usepackage[hidelinks]{hyperref}",
        r"\usepackage[english]{babel}",
        r"\input{glyphtounicode}",
        r"\pdfgentounicode=1",
        r"\pagestyle{empty}" if not is_academic else r"\pagestyle{plain}",
        r"\titleformat{\section}{\vspace{-4pt}\scshape\raggedright\large\bfseries}{}{0em}{}[\titlerule\vspace{-2pt}]",
        r"\setlength{\parindent}{0pt}",
        r"\begin{document}",
        r"\begin{center}",
        f"  {{\\Huge \\scshape {name}}} \\\\[3pt]",
        f"  \\small {contact_line}",
        r"\end{center}",
    ]

    if is_academic and b.get("research_interests"):
        lines.extend([r"\section{Research Interests}", latex_escape(b["research_interests"])])

    if projected["education"]:
        lines.append(r"\section{Education}")
        for ed in projected["education"]:
            inst = latex_escape(ed.get("institution", ""))
            loc = latex_escape(ed.get("location", ""))
            deg = latex_escape(ed.get("degree", ""))
            dates = latex_escape(ed.get("dates", ""))
            gpa = f" (GPA: {latex_escape(ed['gpa'])})" if ed.get("gpa") else ""
            lines.append(f"\\textbf{{{inst}}}, {loc} \\hfill \\textit{{{dates}}} \\\\")
            lines.append(f"{deg}{gpa}")
            if ed.get("coursework"):
                lines.append(f"\\\\ \\small \\textbf{{Coursework:}} {latex_escape(ed['coursework'])}")
            lines.append("")

    if projected["experience"]:
        lines.append(r"\section{Experience}")
        for exp in projected["experience"]:
            title = latex_escape(exp.get("title", ""))
            org = latex_escape(exp.get("organization", ""))
            loc = latex_escape(exp.get("location", ""))
            dates = latex_escape(exp.get("dates", ""))
            lines.append(f"\\textbf{{{title}}} --- {org}, {loc} \\hfill \\textit{{{dates}}}")
            lines.append(r"\begin{itemize}[leftmargin=0.18in, itemsep=1pt, topsep=2pt]")
            for bul in exp.get("selected_bullets", []):
                lines.append(f"  \\item \\small {latex_escape(bul)}")
            lines.append(r"\end{itemize}")

    if projected["publications"]:
        sec_title = "Publications" if is_academic else "Selected Publications"
        lines.append(f"\\section{{{sec_title}}}")
        lines.append(r"\begin{itemize}[leftmargin=0.18in, itemsep=2pt, topsep=2pt]")
        self_name = str(b.get("name", "")).strip().lower()
        for pub in projected["publications"]:
            fmt_authors = []
            for a in pub.get("authors", []):
                esc_a = latex_escape(a)
                if self_name and self_name in str(a).lower():
                    esc_a = f"\\textbf{{{esc_a}}}"
                fmt_authors.append(esc_a)
            title = latex_escape(pub.get("title", ""))
            venue = latex_escape(pub.get("venue", ""))
            year = latex_escape(str(pub.get("year", "")))
            links = []
            if pub.get("arxiv"):
                links.append(f"[\\href{{{pub['arxiv']}}}{{arXiv}}]")
            if pub.get("code"):
                links.append(f"[\\href{{{pub['code']}}}{{Code}}]")
            link_tail = (" " + " ".join(links)) if links else ""
            lines.append(f"  \\item \\small {', '.join(fmt_authors)}. ``{title}.'' \\textit{{{venue}}}, {year}.{link_tail}")
        lines.append(r"\end{itemize}")

    if projected["projects"]:
        lines.append(r"\section{Projects}")
        for proj in projected["projects"]:
            pname = latex_escape(proj.get("name", ""))
            stack = latex_escape(", ".join(proj.get("stack", [])))
            url = f"\\hfill \\href{{{proj['url']}}}{{{latex_escape(proj['url'])}}}" if proj.get("url") else ""
            lines.append(f"\\textbf{{{pname}}} $|$ \\emph{{{stack}}} {url}")
            lines.append(r"\begin{itemize}[leftmargin=0.18in, itemsep=1pt, topsep=2pt]")
            for bul in proj.get("selected_bullets", []):
                lines.append(f"  \\item \\small {latex_escape(bul)}")
            lines.append(r"\end{itemize}")

    if projected["awards"]:
        lines.append(r"\section{Honors \& Awards}")
        lines.append(r"\begin{itemize}[leftmargin=0.18in, itemsep=1pt, topsep=2pt]")
        for aw in projected["awards"]:
            lines.append(f"  \\item \\small {latex_escape(aw.get('title', ''))} \\hfill \\textit{{{latex_escape(str(aw.get('year', '')))}}}")
        lines.append(r"\end{itemize}")

    if projected["service"]:
        lines.append(r"\section{Academic Service}")
        lines.append(r"\begin{itemize}[leftmargin=0.18in, itemsep=1pt, topsep=2pt]")
        for sv in projected["service"]:
            lines.append(f"  \\item \\small {latex_escape(sv.get('role', ''))}")
        lines.append(r"\end{itemize}")

    if projected["skills"]:
        lines.append(r"\section{Technical Skills}")
        lines.append(r"\begin{itemize}[leftmargin=0in, label={}, itemsep=1pt, topsep=2pt]")
        for cat, vals in projected["skills"].items():
            joined = ", ".join(str(v) for v in vals)
            lines.append(f"  \\item \\small \\textbf{{{latex_escape(cat)}:}} {latex_escape(joined)}")
        lines.append(r"\end{itemize}")

    lines.append(r"\end{document}")
    return "\n".join(lines) + "\n"


def render_markdown(projected: Dict[str, Any], role: str) -> str:
    b = projected["basics"]
    lines = [f"# {b.get('name', '')}", f"*{b.get('label', '')}* — {b.get('location', '')} | {b.get('email', '')}", ""]
    if projected["education"]:
        lines.append("## Education")
        for ed in projected["education"]:
            lines.append(f"- **{ed.get('institution', '')}** — {ed.get('degree', '')} ({ed.get('dates', '')})")
        lines.append("")
    if projected["experience"]:
        lines.append("## Experience")
        for exp in projected["experience"]:
            lines.append(f"### {exp.get('title', '')} — {exp.get('organization', '')} ({exp.get('dates', '')})")
            for bul in exp.get("selected_bullets", []):
                lines.append(f"- {bul}")
            lines.append("")
    if projected["publications"]:
        lines.append("## Publications")
        for pub in projected["publications"]:
            lines.append(f"- {', '.join(pub.get('authors', []))}. \"{pub.get('title', '')}.\" *{pub.get('venue', '')}*, {pub.get('year', '')}.")
        lines.append("")
    if projected["projects"]:
        lines.append("## Projects")
        for proj in projected["projects"]:
            lines.append(f"### {proj.get('name', '')} ({', '.join(proj.get('stack', []))})")
            for bul in proj.get("selected_bullets", []):
                lines.append(f"- {bul}")
            lines.append("")
    if projected["skills"]:
        lines.append("## Technical Skills")
        for cat, vals in projected["skills"].items():
            lines.append(f"- **{cat}:** {', '.join(str(v) for v in vals)}")
    return "\n".join(lines) + "\n"


def render_json_resume(projected: Dict[str, Any]) -> str:
    """Render portable JSON Resume v1.0 schema (https://jsonresume.org/schema/)."""
    b = projected["basics"]
    profiles = []
    for net in ("github", "linkedin", "scholar"):
        if b.get(net):
            profiles.append({"network": net.title(), "url": b[net]})
    doc = {
        "basics": {
            "name": b.get("name", ""),
            "label": b.get("label", ""),
            "email": b.get("email", ""),
            "url": b.get("website", ""),
            "location": {"city": b.get("location", "")},
            "profiles": profiles,
        },
        "work": [
            {
                "name": e.get("organization", ""),
                "position": e.get("title", ""),
                "startDate": str(e.get("dates", "")),
                "highlights": e.get("selected_bullets", []),
            }
            for e in projected["experience"]
        ],
        "education": [
            {
                "institution": ed.get("institution", ""),
                "studyType": ed.get("degree", ""),
                "score": ed.get("gpa", ""),
                "startDate": str(ed.get("dates", "")),
            }
            for ed in projected["education"]
        ],
        "publications": [
            {
                "name": p.get("title", ""),
                "publisher": p.get("venue", ""),
                "releaseDate": str(p.get("year", "")),
                "url": p.get("arxiv", p.get("code", "")),
            }
            for p in projected["publications"]
        ],
        "projects": [
            {
                "name": p.get("name", ""),
                "url": p.get("url", ""),
                "keywords": p.get("stack", []),
                "highlights": p.get("selected_bullets", []),
            }
            for p in projected["projects"]
        ],
        "skills": [{"name": k, "keywords": list(v)} for k, v in projected["skills"].items()],
    }
    return json.dumps(doc, indent=2) + "\n"


def cmd_init(args: argparse.Namespace) -> int:
    if not TEMPLATE_PATH.exists():
        print(f"[FAIL] Template missing: {TEMPLATE_PATH}")
        return 1
    out = pathlib.Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(TEMPLATE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"[OK] Initialized master career profile -> {out}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    profile = load_profile(pathlib.Path(args.profile).resolve())
    errors, warnings = validate_profile(profile)
    print(f"=== Master Career Profile Validation: {pathlib.Path(args.profile).name} ===")
    for e in errors:
        print(f"  [FAIL] {e}")
    for w in warnings:
        print(f"  [WARN] {w}")
    if not errors and not warnings:
        print("[OK] Master career profile passed schema, placeholder, and metric checks.")
    return 1 if errors else 0


def cmd_build(args: argparse.Namespace) -> int:
    profile = load_profile(pathlib.Path(args.profile).resolve())
    jd_text = pathlib.Path(args.jd).read_text(encoding="utf-8", errors="ignore") if args.jd else None
    projected, stats = project_profile(
        profile,
        role=args.role,
        jd_text=jd_text,
        max_bullets=args.max_bullets,
        max_projects=args.max_projects,
        max_pubs=args.max_pubs,
    )

    if args.format == "tex":
        rendered = render_latex(projected, args.role)
    elif args.format == "md":
        rendered = render_markdown(projected, args.role)
    else:
        rendered = render_json_resume(projected)

    out = pathlib.Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(rendered, encoding="utf-8")
    print(
        f"[OK] Built {args.role} resume ({args.format}) -> {out} "
        f"[bullets={stats['selected_bullets']}/{stats['total_bullets']}, "
        f"projects={stats['selected_projects']}/{stats['total_projects']}, "
        f"pubs={stats['selected_pubs']}/{stats['total_pubs']}]"
    )
    return 0


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)
        prof_path = tmp_dir / "career_profile.yaml"
        assert cmd_init(argparse.Namespace(out=str(prof_path))) == 0
        prof = load_profile(prof_path)
        errs, warns = validate_profile(prof)
        assert not errs, f"Template had schema errors: {errs}"
        assert any("YOUR_FULL_NAME" in w for w in warns)

        # Clean placeholders for projection tests
        prof["basics"]["name"] = "Alex Rivera"
        prof["basics"]["email"] = "alex@rivera.ai"
        prof["publications"][0]["authors"][0] = "Alex Rivera*"
        clean_path = tmp_dir / "clean.json"
        clean_path.write_text(json.dumps(prof), encoding="utf-8")
        errs2, warns2 = validate_profile(load_profile(clean_path))
        assert not errs2 and not warns2, f"Unexpected clean profile issues: {errs2}, {warns2}"

        jd_path = tmp_dir / "jd.txt"
        jd_path.write_text("Seeking ML Systems Engineer for vLLM FP8 KV-cache quantization and PyTorch FSDP.", encoding="utf-8")

        tex_out = tmp_dir / "resume_ml.tex"
        md_out = tmp_dir / "resume_ml.md"
        jr_out = tmp_dir / "resume_swe.json"
        cv_out = tmp_dir / "cv_academic.tex"

        assert cmd_build(argparse.Namespace(profile=str(clean_path), role="ml", jd=str(jd_path), format="tex", max_bullets=2, max_projects=1, max_pubs=1, out=str(tex_out))) == 0
        assert cmd_build(argparse.Namespace(profile=str(clean_path), role="ml", jd=str(jd_path), format="md", max_bullets=2, max_projects=1, max_pubs=1, out=str(md_out))) == 0
        assert cmd_build(argparse.Namespace(profile=str(clean_path), role="swe", jd=None, format="json-resume", max_bullets=2, max_projects=1, max_pubs=1, out=str(jr_out))) == 0
        assert cmd_build(argparse.Namespace(profile=str(clean_path), role="academic", jd=None, format="tex", max_bullets=3, max_projects=2, max_pubs=4, out=str(cv_out))) == 0

        tex_txt = tex_out.read_text(encoding="utf-8")
        assert "\\pdfgentounicode=1" in tex_txt
        assert "38\\%" in tex_txt
        assert "\\textbf{Alex Rivera*}" in tex_txt
        assert "Research Interests" not in tex_txt

        cv_txt = cv_out.read_text(encoding="utf-8")
        assert "Research Interests" in cv_txt and "Academic Service" in cv_txt

        jr_obj = json.loads(jr_out.read_text(encoding="utf-8"))
        assert jr_obj["basics"]["name"] == "Alex Rivera" and len(jr_obj["work"]) == 1

    print("[OK] career_profile_factory.py self-test passed (init + validate + JD-ranked LaTeX/MD/JSON-Resume + academic CV).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Master career profile validator & role-tailored resume factory.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification tests.")
    sub = parser.add_subparsers(dest="cmd")

    p_in = sub.add_parser("init", help="Create a starter master career_profile.yaml.")
    p_in.add_argument("--out", required=True)
    p_in.set_defaults(func=cmd_init)

    p_va = sub.add_parser("validate", help="Validate a master career profile (.yaml or .json).")
    p_va.add_argument("--profile", required=True)
    p_va.set_defaults(func=cmd_validate)

    p_bd = sub.add_parser("build", help="Compile a role-targeted resume from the master career profile.")
    p_bd.add_argument("--profile", required=True)
    p_bd.add_argument("--role", default="ml", help="Target track (swe, ml, research, quant, systems, academic, all).")
    p_bd.add_argument("--jd", default=None, help="Optional Job Description file for keyword-ranked selection.")
    p_bd.add_argument("--format", choices=["tex", "md", "json-resume"], default="tex")
    p_bd.add_argument("--max-bullets", type=int, default=3)
    p_bd.add_argument("--max-projects", type=int, default=2)
    p_bd.add_argument("--max-pubs", type=int, default=4)
    p_bd.add_argument("--out", required=True)
    p_bd.set_defaults(func=cmd_build)

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if not hasattr(args, "func"):
        parser.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
