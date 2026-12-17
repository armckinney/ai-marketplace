"""Best-effort non-secret cache mapping Databricks workspace host -> workspace ID."""

from __future__ import annotations

import json
import pathlib
from typing import Mapping


def cache_path(environ: Mapping[str, str]) -> pathlib.Path:
    """Return the workspace-ID cache file path (`~/.cache/unity-ontology/workspaces.json`)."""
    base = environ.get("XDG_CACHE_HOME") or "~/.cache"
    return pathlib.Path(base).expanduser() / "unity-ontology" / "workspaces.json"


def read_cached_workspace_id(host: str, environ: Mapping[str, str]) -> str:
    """Look up a previously cached numeric workspace ID for `host`."""
    path = cache_path(environ)
    if not path.is_file():
        return ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    val = str(data.get(host, "")).strip()
    return val if val.isdigit() else ""


def write_cached_workspace_id(
    host: str, workspace_id: str, environ: Mapping[str, str]
) -> None:
    """Persist only the non-secret `host -> workspace_id` mapping (mode 0600)."""
    if not host or not workspace_id.isdigit():
        return
    path = cache_path(environ)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        existing: dict[str, str] = {}
        if path.is_file():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    existing = {str(k): str(v) for k, v in loaded.items()}
            except (OSError, json.JSONDecodeError):
                existing = {}
        existing[host] = workspace_id
        path.write_text(json.dumps(existing, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        try:
            path.chmod(0o600)
        except OSError:
            pass
    except OSError:
        # Caching is best-effort; never fail MCP startup on read-only cache directories.
        pass
