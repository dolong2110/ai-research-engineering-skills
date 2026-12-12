#!/usr/bin/env python3
"""Static SQL zero-downtime migration linter and OpenAPI production contract auditor."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tempfile
from typing import Dict, List, Tuple


def audit_sql_text(sql: str) -> Tuple[List[str], List[str]]:
    """Return (errors, warnings) for production SQL migration & query hazards."""
    errors: List[str] = []
    warnings: List[str] = []

    # Strip line comments for cleaner pattern checks
    cleaned = re.sub(r"--[^\n]*", "", sql)
    stmts = [s.strip() for s in cleaned.split(";") if s.strip()]

    for idx, stmt in enumerate(stmts, start=1):
        upper = re.sub(r"\s+", " ", stmt).upper()

        if re.search(r"\bCREATE\s+(UNIQUE\s+)?INDEX\b", upper) and "CONCURRENTLY" not in upper:
            errors.append(f"Stmt #{idx}: `CREATE INDEX` without `CONCURRENTLY` locks writes on live tables.")

        if re.search(r"\bALTER\s+TABLE\b.*\bADD\s+(COLUMN\s+)?\w+.*\bNOT\s+NULL\b", upper) and "DEFAULT" not in upper:
            errors.append(f"Stmt #{idx}: `ALTER TABLE ... ADD COLUMN ... NOT NULL` without `DEFAULT` fails on non-empty tables.")

        if re.search(r"\bALTER\s+TABLE\b.*\b(RENAME\s+COLUMN|DROP\s+COLUMN)\b", upper):
            warnings.append(
                f"Stmt #{idx}: Destructive `RENAME/DROP COLUMN` — ensure Expand -> Migrate -> Contract dual-read rollout is complete."
            )

        if re.search(r"\b(DELETE\s+FROM|UPDATE)\b", upper) and "WHERE" not in upper:
            errors.append(f"Stmt #{idx}: Unbounded `UPDATE`/`DELETE` missing a `WHERE` clause.")

        if re.search(r"\bSELECT\s+\*\s+FROM\b", upper):
            warnings.append(f"Stmt #{idx}: `SELECT *` breaks column projection stability and prevents index-only scans.")

        if re.search(r"\bOFFSET\s+\d+", upper):
            warnings.append(f"Stmt #{idx}: `OFFSET` pagination degrades linearly at high page depth — prefer keyset/cursor pagination.")

    return errors, warnings


def audit_openapi_spec(spec: Dict[str, object]) -> Tuple[List[str], List[str]]:
    """Audit an OpenAPI 3.x JSON dict for pagination, error envelopes, and POST idempotency."""
    errors: List[str] = []
    warnings: List[str] = []
    paths = spec.get("paths")
    if not isinstance(paths, dict) or not paths:
        errors.append("OpenAPI spec has no `paths` defined.")
        return errors, warnings

    for route, methods in paths.items():
        if not isinstance(methods, dict):
            continue
        for method, op in methods.items():
            m = method.lower()
            if m not in {"get", "post", "put", "patch", "delete"} or not isinstance(op, dict):
                continue

            responses = op.get("responses", {})
            if isinstance(responses, dict):
                has_err = any(str(code).startswith(("4", "5")) or str(code) == "default" for code in responses)
                if not has_err:
                    warnings.append(f"{m.upper()} {route}: No 4xx/5xx or default error response schema documented.")

            params = op.get("parameters", [])
            param_names = {
                str(p.get("name", "")).lower() for p in params if isinstance(p, dict)
            } if isinstance(params, list) else set()

            if m == "get" and "{" not in str(route):
                if not (param_names & {"cursor", "page_token", "after", "limit", "page_size"}):
                    warnings.append(f"GET {route}: Collection endpoint missing cursor/limit pagination parameters.")

            if m == "post":
                if "idempotency-key" not in param_names:
                    warnings.append(f"POST {route}: Consider accepting `Idempotency-Key` header for safe retries.")

    return errors, warnings


def cmd_sql(args: argparse.Namespace) -> int:
    sql = pathlib.Path(args.input).read_text(encoding="utf-8")
    errors, warnings = audit_sql_text(sql)
    print(f"=== SQL Migration & Query Audit ({args.input}) ===")
    for e in errors:
        print(f"  [FAIL] {e}")
    for w in warnings:
        print(f"  [WARN] {w}")
    if not errors and not warnings:
        print("[OK] No SQL lock, downtime, or pagination hazards found.")
    return 1 if errors else 0


def cmd_openapi(args: argparse.Namespace) -> int:
    spec = json.loads(pathlib.Path(args.input).read_text(encoding="utf-8"))
    errors, warnings = audit_openapi_spec(spec)
    print(f"=== OpenAPI Contract Audit ({args.input}) ===")
    for e in errors:
        print(f"  [FAIL] {e}")
    for w in warnings:
        print(f"  [WARN] {w}")
    if not errors and not warnings:
        print("[OK] OpenAPI spec passed pagination, error-envelope, and idempotency checks.")
    return 1 if errors else 0


def run_self_test() -> int:
    bad_sql = """
    CREATE INDEX idx_users_email ON users (email);
    ALTER TABLE orders ADD COLUMN region TEXT NOT NULL;
    SELECT * FROM orders ORDER BY id OFFSET 5000 LIMIT 50;
    DELETE FROM sessions;
    """
    errs, warns = audit_sql_text(bad_sql)
    assert len(errs) == 3, f"Expected 3 SQL errors, got {errs}"
    assert len(warns) == 2, f"Expected 2 SQL warnings, got {warns}"

    good_sql = """
    CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_email ON users (email);
    ALTER TABLE orders ADD COLUMN region TEXT DEFAULT 'us' NOT NULL;
    SELECT id, created_at FROM orders WHERE id < :cursor ORDER BY id DESC LIMIT 50;
    """
    errs_ok, warns_ok = audit_sql_text(good_sql)
    assert not errs_ok and not warns_ok, f"Unexpected issues on safe SQL: {errs_ok}, {warns_ok}"

    with tempfile.TemporaryDirectory() as tmp:
        spec_path = pathlib.Path(tmp) / "openapi.json"
        spec_obj = {
            "openapi": "3.1.0",
            "paths": {
                "/v1/jobs": {
                    "get": {"responses": {"200": {"description": "ok"}}},
                    "post": {"responses": {"201": {"description": "created"}, "400": {"description": "bad"}}},
                }
            },
        }
        spec_path.write_text(json.dumps(spec_obj), encoding="utf-8")
        o_errs, o_warns = audit_openapi_spec(spec_obj)
        assert not o_errs and len(o_warns) == 3, f"Expected 3 OpenAPI warnings, got {o_warns}"

    print("[OK] audit_sql_and_openapi.py self-test passed (SQL lock/downtime linter + OpenAPI contract audit).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint SQL migrations/queries and audit OpenAPI contracts.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in deterministic verification tests.")
    sub = parser.add_subparsers(dest="cmd")

    p_sql = sub.add_parser("sql", help="Audit a .sql migration or query file.")
    p_sql.add_argument("--input", required=True)
    p_sql.set_defaults(func=cmd_sql)

    p_api = sub.add_parser("openapi", help="Audit an OpenAPI JSON specification.")
    p_api.add_argument("--input", required=True)
    p_api.set_defaults(func=cmd_openapi)

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if not hasattr(args, "func"):
        parser.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
