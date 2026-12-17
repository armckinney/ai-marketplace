"""Databricks CLI queries and SCIM header fallback for workspace metadata."""

from __future__ import annotations

import json
import shutil
import subprocess
import urllib.error
import urllib.request
from typing import Any, Mapping

CLI_TIMEOUT_SECONDS = 8


def run_databricks_json(
    args: list[str], environ: Mapping[str, str]
) -> dict[str, Any] | list[Any] | None:
    """Run `databricks <args> --output json` and return parsed JSON, or None on error."""
    dbx = shutil.which("databricks", path=environ.get("PATH"))
    if not dbx:
        return None
    try:
        proc = subprocess.run(
            [dbx, *args, "--output", "json"],
            capture_output=True,
            text=True,
            timeout=CLI_TIMEOUT_SECONDS,
            env=dict(environ),
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None


def list_cli_profiles(environ: Mapping[str, str]) -> list[dict[str, Any]]:
    """Return profile dicts from `databricks auth profiles --output json`."""
    data = run_databricks_json(["auth", "profiles"], environ)
    if isinstance(data, dict) and isinstance(data.get("profiles"), list):
        return [entry for entry in data["profiles"] if isinstance(entry, dict)]
    if isinstance(data, list):
        return [entry for entry in data if isinstance(entry, dict)]
    return []


def describe_host(profile: str, environ: Mapping[str, str]) -> str:
    """Return active workspace host from `databricks auth describe --output json`."""
    args = ["auth", "describe"]
    if profile:
        args.extend(["--profile", profile])
    data = run_databricks_json(args, environ)
    if not isinstance(data, dict):
        return ""
    details = data.get("details") if isinstance(data.get("details"), dict) else {}
    return str(details.get("host") or data.get("host") or "").strip()


def fetch_metastore_workspace_id(profile: str, environ: Mapping[str, str]) -> str:
    """Query `databricks metastores current --output json` for the numeric workspace ID."""
    args = ["metastores", "current"]
    if profile:
        args.extend(["--profile", profile])
    data = run_databricks_json(args, environ)
    if isinstance(data, dict) and data.get("workspace_id") is not None:
        wid = str(data["workspace_id"]).strip()
        return wid if wid.isdigit() else ""
    return ""


def fetch_scim_org_id(host: str, profile: str, environ: Mapping[str, str]) -> str:
    """Fallback matching `WorkspaceClient.get_workspace_id()` via `X-Databricks-Org-Id`."""
    args = ["auth", "token"]
    if profile:
        args.extend(["--profile", profile])
    token_data = run_databricks_json(args, environ)
    if not isinstance(token_data, dict):
        return ""
    access_token = str(token_data.get("access_token") or "").strip()
    if not access_token:
        return ""

    req = urllib.request.Request(
        f"https://{host}/api/2.0/preview/scim/v2/Me",
        headers={"Authorization": f"Bearer {access_token}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=CLI_TIMEOUT_SECONDS) as resp:
            org_id = (resp.headers.get("X-Databricks-Org-Id") or "").strip()
            return org_id if org_id.isdigit() else ""
    except (OSError, urllib.error.URLError):
        return ""
