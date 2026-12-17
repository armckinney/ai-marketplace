# `unity-ontology` Plugin

- **Version**: `0.1.0`
- **License**: `Apache-2.0`
- **Source**: [`plugins/unity-ontology/`](../../plugins/unity-ontology)
- **Setup & Preflight README**: [`plugins/unity-ontology/README.md`](../../plugins/unity-ontology/README.md)

## Purpose

Connects AI coding assistants to **Databricks Unity Ontology** (Genie One MCP via `uvx uc-mcp-proxy` using Databricks CLI OAuth) and equips agents with a focused skill to ground domain definitions, business rules, metrics/KPIs, and dataset caveats before answering—while capturing new organizational knowledge as reviewable drafts safely.

## What's Included

| Component | Path | Summary |
| :--- | :--- | :--- |
| **MCP Server** | [`mcp.json`](../../plugins/unity-ontology/mcp.json), [`.mcp.json`](../../plugins/unity-ontology/.mcp.json), [`mcp_config.json`](../../plugins/unity-ontology/mcp_config.json) | Configures `databricks-uo` via stdio (`uvx uc-mcp-proxy`) parameterized by environment variables (`DATABRICKS_HOST`, `DATABRICKS_WORKSPACE_ID`, `DATABRICKS_CONFIG_PROFILE`, or `UNITY_ONTOLOGY_MCP_URL`). |
| **MCP Launcher** | [`scripts/databricks-uo-mcp.py`](../../plugins/unity-ontology/scripts/databricks-uo-mcp.py) | Zero-dependency Python launcher that auto-detects the authenticated Databricks CLI profile, host, and workspace ID (with optional env overrides and `--check`), then `exec`s `uvx uc-mcp-proxy`. |
| **Skills (1)** | [`skills/unity-ontology/SKILL.md`](../../plugins/unity-ontology/skills/unity-ontology/SKILL.md) | Enforces grounding, full asset inspection with citations, feedback submission, and duplicate-checked, secret-free draft page creation. |
| **Ruleset / Subagents** | — | Intentionally omitted so general coding/syntax tasks incur no extra context overhead. |

## Skills

| Skill | When to Use | Key Details |
| :--- | :--- | :--- |
| **`unity-ontology`** | Domain definitions, business rules, metrics/KPIs, acronyms, entities, authoritative sources, dataset caveats, or saving corrected rules to Unity Ontology (explicitly excludes general coding/syntax tasks). | Orchestrates all five Unity Ontology MCP tools (`ontology_search`, `ontology_get_asset_info`, `ontology_list_domains`, `ontology_create_page`, `ontology_submit_feedback`): search first without guessing, inspect full asset details and cite pages/snippets, close the feedback loop (unless read-only), and capture new rules safely after duplicate check, domain confirmation, and secret/PII screening. |

## Prerequisites & Quick Setup

1. Install **`databricks` CLI** and **`uv` / `uvx`**.
2. Authenticate a profile via OAuth:
   ```bash
   databricks auth login --host https://<WORKSPACE_HOST> --profile <PROFILE>
   ```
3. Verify effective grants (`EXECUTE` on `mcp_service` `system.ai.genie_one_mcp`):
   ```bash
   databricks grants get-effective mcp_service system.ai.genie_one_mcp --profile <PROFILE>
   ```
4. Verify auto-detected configuration (no env vars needed if you have a single or `[DEFAULT]` profile; set `DATABRICKS_CONFIG_PROFILE` only to pick among multiple profiles):
   ```bash
   python3 plugins/unity-ontology/scripts/databricks-uo-mcp.py --check
   ```
5. Verify tool discovery in your agent (e.g., `/mcp` in `agy`).

For full setup instructions and the optional **local Unity Catalog OSS (`ontology` branch)** fallback (`http://localhost:8080/api/2.1/unity-catalog/mcp/ontology`), see [`plugins/unity-ontology/README.md`](../../plugins/unity-ontology/README.md).
