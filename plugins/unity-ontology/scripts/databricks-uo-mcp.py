#!/usr/bin/env python3
"""Stdio MCP launcher for Databricks Unity Ontology via `uvx uc-mcp-proxy`.

Parameterizes the Genie One MCP endpoint from environment variables (and optional
Databricks CLI profile host lookup in `~/.databrickscfg`) without hardcoding
workspace hosts, workspace IDs, or credentials in repository manifests.
"""

from __future__ import annotations

import argparse
import configparser
import os
import pathlib
import shlex
import shutil
import sys
from urllib.parse import urlparse

GENIE_ONE_MCP_PATH = "/ai-gateway/mcp-services/system.ai.genie_one_mcp"


def _read_profile_host(profile: str) -> str:
    """Read `host` for a Databricks CLI profile from `~/.databrickscfg` when present."""
    cfg_file = os.environ.get("DATABRICKS_CONFIG_FILE") or "~/.databrickscfg"
    cfg_path = pathlib.Path(cfg_file).expanduser()
    if not cfg_path.is_file():
        return ""
    parser = configparser.ConfigParser()
    try:
        parser.read(cfg_path, encoding="utf-8")
    except configparser.Error:
        return ""
    if profile in parser:
        return parser[profile].get("host", "").strip()
    return ""


def _normalize_host(raw_host: str) -> str:
    """Strip scheme and trailing slashes so both hostnames and URLs work."""
    host = raw_host.strip()
    if host.startswith("https://"):
        host = host[len("https://") :]
    elif host.startswith("http://"):
        host = host[len("http://") :]
    return host.rstrip("/")


def resolve_command(env: dict[str, str] | None = None) -> tuple[list[str], str]:
    """Build the `uvx uc-mcp-proxy` command and describe the target mode.

    Resolution order:
    1. `UNITY_ONTOLOGY_MCP_URL` (explicit endpoint override, e.g., local UC OSS).
    2. `DATABRICKS_HOST` (or `~/.databrickscfg` host for `DATABRICKS_CONFIG_PROFILE`)
       combined with `DATABRICKS_WORKSPACE_ID` targeting `system.ai.genie_one_mcp`.
    """
    environ = env if env is not None else os.environ
    explicit_url = environ.get("UNITY_ONTOLOGY_MCP_URL", "").strip()
    profile = environ.get("DATABRICKS_CONFIG_PROFILE", "").strip()

    if explicit_url:
        parsed = urlparse(explicit_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError(
                f"Invalid UNITY_ONTOLOGY_MCP_URL '{explicit_url}': expected an http(s):// URL."
            )
        is_local = parsed.hostname in ("localhost", "127.0.0.1", "::1")
        cmd = ["uvx", "uc-mcp-proxy", "--url", explicit_url]
        if profile:
            cmd.extend(["--profile", profile])
        elif not is_local:
            cmd.extend(["--profile", "DEFAULT"])
        mode = "local-override" if is_local else "custom-url"
        return cmd, mode

    effective_profile = profile or "DEFAULT"
    raw_host = environ.get("DATABRICKS_HOST", "").strip()
    if not raw_host and env is None:
        raw_host = _read_profile_host(effective_profile)
    host = _normalize_host(raw_host)
    workspace_id = environ.get("DATABRICKS_WORKSPACE_ID", "").strip()

    missing: list[str] = []
    if not host:
        missing.append("DATABRICKS_HOST (or `host` in ~/.databrickscfg)")
    if not workspace_id:
        missing.append("DATABRICKS_WORKSPACE_ID")
    if missing:
        raise ValueError(
            "Missing required Unity Ontology configuration: "
            + ", ".join(missing)
            + ". Set those environment variables or set UNITY_ONTOLOGY_MCP_URL."
        )

    url = f"https://{host}{GENIE_ONE_MCP_PATH}?o={workspace_id}"
    cmd = ["uvx", "uc-mcp-proxy", "--url", url, "--profile", effective_profile]
    return cmd, "databricks-genie-one"


def run_check() -> int:
    """Validate prerequisites and print the resolved `uvx uc-mcp-proxy` command."""
    uvx_path = shutil.which("uvx")
    dbx_path = shutil.which("databricks")

    print(f"uvx:        {uvx_path or 'MISSING (install uv: https://docs.astral.sh/uv/)'}")
    print(f"databricks: {dbx_path or 'MISSING (install Databricks CLI)'}")

    try:
        cmd, mode = resolve_command()
    except ValueError as exc:
        print(f"config:     INVALID — {exc}", file=sys.stderr)
        return 1

    print(f"mode:       {mode}")
    print(f"command:    {shlex.join(cmd)}")
    if not uvx_path:
        return 1
    return 0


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
    args = parser.parse_args()

    if args.check:
        return run_check()

    try:
        cmd, _ = resolve_command()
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
