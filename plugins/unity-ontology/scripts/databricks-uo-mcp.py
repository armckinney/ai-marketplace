#!/usr/bin/env python3
"""Stdio MCP launcher entrypoint for Databricks Unity Ontology (`uvx uc-mcp-proxy`)."""

from __future__ import annotations

import argparse
import os
import pathlib
import shlex
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from databricks_uo import resolve_command  # noqa: E402


def run_check(refresh_cache: bool = False) -> int:
    """Validate prerequisites and print the resolved `uvx uc-mcp-proxy` command."""
    uvx_path = shutil.which("uvx")
    dbx_path = shutil.which("databricks")

    print(f"uvx:          {uvx_path or 'MISSING (install uv: https://docs.astral.sh/uv/)'}")
    print(f"databricks:   {dbx_path or 'MISSING (install Databricks CLI)'}")

    try:
        cmd, mode, sources = resolve_command(refresh_cache=refresh_cache)
    except ValueError as exc:
        print(f"config:       INVALID — {exc}", file=sys.stderr)
        return 1

    print(f"mode:         {mode}")
    for key, val in sources.items():
        print(f"{key + ':':<14}{val}")
    print(f"command:      {shlex.join(cmd)}")
    return 0 if uvx_path else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Launch Databricks Unity Ontology MCP server via `uvx uc-mcp-proxy`."
    )
    parser.add_argument(
        "--check",
        "--dry-run",
        action="store_true",
        dest="check",
        help="Validate prerequisites and print the resolved command without launching.",
    )
    parser.add_argument(
        "--refresh-cache",
        action="store_true",
        help="Ignore cached workspace ID and re-query Databricks CLI.",
    )
    args = parser.parse_args()

    if args.check:
        return run_check(refresh_cache=args.refresh_cache)

    try:
        cmd, _, _ = resolve_command(refresh_cache=args.refresh_cache)
    except ValueError as exc:
        print(f"databricks-uo: {exc}", file=sys.stderr)
        return 1

    uvx_path = shutil.which("uvx")
    if not uvx_path:
        print(
            "databricks-uo: `uvx` not found on PATH. Install uv (https://docs.astral.sh/uv/).",
            file=sys.stderr,
        )
        return 1

    os.execvp(uvx_path, cmd)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
