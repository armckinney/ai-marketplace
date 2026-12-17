"""Resolve active Databricks profile, host, workspace ID, and `uvx uc-mcp-proxy` args."""

from __future__ import annotations

import os
from typing import Mapping
from urllib.parse import urlparse

from .cache import cache_path, read_cached_workspace_id, write_cached_workspace_id
from .cli import (
    describe_host,
    fetch_metastore_workspace_id,
    fetch_scim_org_id,
    list_cli_profiles,
)
from .config import extract_workspace_id_from_host, normalize_host, read_databrickscfg

GENIE_ONE_MCP_PATH = "/ai-gateway/mcp-services/system.ai.genie_one_mcp"


def resolve_profile(
    environ: Mapping[str, str],
    profiles: dict[str, dict[str, str]],
    explicit_host: str,
) -> tuple[str, str]:
    """Resolve active Databricks CLI profile name and its discovery source."""
    env_profile = environ.get("DATABRICKS_CONFIG_PROFILE", "").strip()
    if env_profile:
        return env_profile, "env (DATABRICKS_CONFIG_PROFILE)"

    norm_explicit_host = normalize_host(explicit_host)
    if norm_explicit_host:
        for name, cfg in profiles.items():
            if normalize_host(cfg.get("host", "")) == norm_explicit_host:
                return name, "~/.databrickscfg (matched DATABRICKS_HOST)"

    if "DEFAULT" in profiles and profiles["DEFAULT"].get("host"):
        return "DEFAULT", "~/.databrickscfg ([DEFAULT])"

    hosted = [name for name, cfg in profiles.items() if cfg.get("host")]
    if len(hosted) == 1:
        return hosted[0], "~/.databrickscfg (only profile)"

    cli_entries = list_cli_profiles(environ)
    valid_entries = [e for e in cli_entries if e.get("valid") is True and e.get("name")]
    if len(valid_entries) == 1:
        return str(valid_entries[0]["name"]), "databricks auth profiles (only valid profile)"
    if len(cli_entries) == 1 and cli_entries[0].get("name"):
        return str(cli_entries[0]["name"]), "databricks auth profiles (only profile)"

    if len(hosted) > 1:
        names = ", ".join(hosted)
        raise ValueError(
            f"Multiple Databricks profiles found ({names}) with no [DEFAULT]. "
            "Set DATABRICKS_CONFIG_PROFILE to choose one."
        )

    return "DEFAULT", "default"


def resolve_host(
    environ: Mapping[str, str],
    profiles: dict[str, dict[str, str]],
    profile: str,
) -> tuple[str, str, str]:
    """Return `(normalized_host, raw_host, source)`."""
    env_host = environ.get("DATABRICKS_HOST", "").strip()
    if env_host:
        return normalize_host(env_host), env_host, "env (DATABRICKS_HOST)"

    cfg_host = profiles.get(profile, {}).get("host", "").strip()
    if cfg_host:
        return normalize_host(cfg_host), cfg_host, f"~/.databrickscfg ([{profile}])"

    cli_host = describe_host(profile, environ)
    if cli_host:
        return normalize_host(cli_host), cli_host, "databricks auth describe"

    return "", "", ""


def resolve_workspace_id(
    host: str,
    raw_host: str,
    profile: str,
    environ: Mapping[str, str],
    *,
    refresh_cache: bool = False,
) -> tuple[str, str]:
    """Resolve numeric workspace ID from env, URL/host, cache, or Databricks CLI."""
    env_wid = environ.get("DATABRICKS_WORKSPACE_ID", "").strip()
    if env_wid:
        return env_wid, "env (DATABRICKS_WORKSPACE_ID)"

    parsed_wid = extract_workspace_id_from_host(raw_host)
    if parsed_wid:
        return parsed_wid, "host URL"

    if not refresh_cache:
        cached = read_cached_workspace_id(host, environ)
        if cached:
            return cached, f"cache ({cache_path(environ)})"

    ms_wid = fetch_metastore_workspace_id(profile, environ)
    if ms_wid:
        write_cached_workspace_id(host, ms_wid, environ)
        return ms_wid, "databricks metastores current"

    scim_wid = fetch_scim_org_id(host, profile, environ)
    if scim_wid:
        write_cached_workspace_id(host, scim_wid, environ)
        return scim_wid, "X-Databricks-Org-Id header (databricks auth token)"

    return "", ""


def resolve_command(
    env: Mapping[str, str] | None = None,
    *,
    refresh_cache: bool = False,
) -> tuple[list[str], str, dict[str, str]]:
    """Build the `uvx uc-mcp-proxy` command, mode label, and resolution sources."""
    environ = env if env is not None else os.environ
    explicit_url = environ.get("UNITY_ONTOLOGY_MCP_URL", "").strip()
    explicit_profile = environ.get("DATABRICKS_CONFIG_PROFILE", "").strip()

    if explicit_url:
        parsed = urlparse(explicit_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError(
                f"Invalid UNITY_ONTOLOGY_MCP_URL '{explicit_url}': expected an http(s):// URL."
            )
        is_local = parsed.hostname in ("localhost", "127.0.0.1", "::1")
        cmd = ["uvx", "uc-mcp-proxy", "--url", explicit_url]
        sources = {"url": "env (UNITY_ONTOLOGY_MCP_URL)"}
        if explicit_profile:
            cmd.extend(["--profile", explicit_profile])
            sources["profile"] = "env (DATABRICKS_CONFIG_PROFILE)"
        elif not is_local:
            profiles = read_databrickscfg(environ)
            profile, prof_src = resolve_profile(environ, profiles, "")
            cmd.extend(["--profile", profile])
            sources["profile"] = prof_src
        mode = "local-override" if is_local else "custom-url"
        return cmd, mode, sources

    profiles = read_databrickscfg(environ)
    env_host = environ.get("DATABRICKS_HOST", "").strip()
    profile, profile_src = resolve_profile(environ, profiles, env_host)
    host, raw_host, host_src = resolve_host(environ, profiles, profile)

    if not host:
        raise ValueError(
            "Could not determine Databricks workspace host. Run "
            "`databricks auth login --host https://<WORKSPACE_HOST> --profile <PROFILE>` "
            "or set DATABRICKS_HOST (or UNITY_ONTOLOGY_MCP_URL)."
        )

    workspace_id, wid_src = resolve_workspace_id(
        host, raw_host, profile, environ, refresh_cache=refresh_cache
    )
    if not workspace_id:
        raise ValueError(
            f"Could not determine workspace ID for '{host}' (profile '{profile}'). "
            "Ensure you are logged in (`databricks auth login`) with Unity Catalog access, "
            "or set DATABRICKS_WORKSPACE_ID."
        )

    url = f"https://{host}{GENIE_ONE_MCP_PATH}?o={workspace_id}"
    cmd = ["uvx", "uc-mcp-proxy", "--url", url, "--profile", profile]
    sources = {
        "profile": f"{profile} ({profile_src})",
        "host": f"{host} ({host_src})",
        "workspace_id": f"{workspace_id} ({wid_src})",
    }
    return cmd, "databricks-genie-one", sources
