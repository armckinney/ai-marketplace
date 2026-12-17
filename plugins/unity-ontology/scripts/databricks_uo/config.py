"""Databricks host normalization, URL parsing, and ~/.databrickscfg reading."""

from __future__ import annotations

import configparser
import pathlib
import re
from typing import Mapping
from urllib.parse import parse_qs, urlparse

AZURE_HOST_RE = re.compile(r"^adb-(\d+)\.\d+\.azuredatabricks\.net$", re.IGNORECASE)


def normalize_host(raw_host: str) -> str:
    """Return bare `hostname[:port]` from either a hostname or full URL."""
    raw = raw_host.strip()
    if not raw:
        return ""
    if "://" not in raw:
        raw = f"https://{raw}"
    return urlparse(raw).netloc.rstrip("/")


def extract_workspace_id_from_host(raw_host: str) -> str:
    """Extract numeric workspace ID from `?o=<id>` query or Azure `adb-<id>` host."""
    raw = raw_host.strip()
    if not raw:
        return ""
    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    org_values = parse_qs(parsed.query).get("o", [])
    if org_values and org_values[0].strip().isdigit():
        return org_values[0].strip()
    match = AZURE_HOST_RE.match(parsed.hostname or "")
    return match.group(1) if match else ""


def read_databrickscfg(environ: Mapping[str, str]) -> dict[str, dict[str, str]]:
    """Read profile sections from `$DATABRICKS_CONFIG_FILE` or `~/.databrickscfg`."""
    cfg_file = environ.get("DATABRICKS_CONFIG_FILE") or "~/.databrickscfg"
    cfg_path = pathlib.Path(cfg_file).expanduser()
    if not cfg_path.is_file():
        return {}

    # Preserve `[DEFAULT]` as its own section without leaking keys into named sections.
    parser = configparser.ConfigParser(default_section="__NO_INHERIT__")
    try:
        parser.read(cfg_path, encoding="utf-8")
    except configparser.Error:
        return {}

    return {
        section: {k.lower(): v.strip() for k, v in parser.items(section)}
        for section in parser.sections()
    }
