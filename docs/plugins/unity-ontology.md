# `unity-ontology` Plugin

- **Version**: `0.1.0`
- **License**: `Apache-2.0`
- **Source**: [`plugins/unity-ontology/`](../../plugins/unity-ontology)
- **Setup & Preflight README**: [`plugins/unity-ontology/README.md`](../../plugins/unity-ontology/README.md)
- **Upstream Proxy**: [`armckinney/databricks-mcp-proxy`](https://github.com/armckinney/databricks-mcp-proxy)

## Purpose

Connects AI coding assistants to **Databricks Unity Ontology** (Unity Gateway `system.ai.genie_one_mcp` over Streamable HTTP via `databricks-mcp-proxy` and Databricks Unified Auth) and equips agents with focused skills to ground domain definitions, business rules, metrics/KPIs, and dataset caveats before answering—while capturing new organizational knowledge as reviewable drafts safely.

## What's Included

| Component | Path | Summary |
| :--- | :--- | :--- |
| **MCP Server** | [`mcp.json`](../../plugins/unity-ontology/mcp.json), [`.mcp.json`](../../plugins/unity-ontology/.mcp.json), [`mcp_config.json`](../../plugins/unity-ontology/mcp_config.json) | Configures `uo` over stdio via `databricks-mcp-proxy serve --service system.ai.genie_one_mcp` (zero Python/uvx dependencies; zero pre-script resolver). |
| **Skills (2)** | [`skills/ontology/SKILL.md`](../../plugins/unity-ontology/skills/ontology/SKILL.md), [`skills/setup/SKILL.md`](../../plugins/unity-ontology/skills/setup/SKILL.md) | Domain grounding & safe knowledge capture (`ontology`), plus host binary install & preflight verification (`setup`). |
| **Ruleset / Subagents** | — | Intentionally omitted so general coding/syntax tasks incur no extra context overhead. |

## Skills

| Skill | When to Use | Key Details |
| :--- | :--- | :--- |
| **`ontology`** | Domain definitions, business rules, metrics/KPIs, acronyms, entities, authoritative sources, dataset caveats, or saving corrected rules to Unity Ontology (explicitly excludes general coding/syntax tasks). | Orchestrates all five Unity Ontology MCP tools (`ontology_search`, `ontology_get_asset_info`, `ontology_list_domains`, `ontology_create_page`, `ontology_submit_feedback`): search first without guessing, inspect full asset details and cite pages/snippets, close the feedback loop (unless read-only), and capture new rules safely after duplicate check, domain confirmation, and secret/PII screening. |
| **`setup`** | Installing `databricks-mcp-proxy` on a host machine or verifying Unity Ontology MCP connectivity. | Checks `PATH` before installing via `packaging/install.sh` (`curl \| bash`), verifies `databricks` CLI, runs `databricks-mcp-proxy check --service system.ai.genie_one_mcp`, and confirms `EXECUTE` grants. |

## Prerequisites & Quick Setup

1. Install **`databricks-mcp-proxy`** on your `PATH`:
   - **Host machine** (or run `/unity-ontology:setup`):
     ```bash
     curl -sSL https://raw.githubusercontent.com/armckinney/databricks-mcp-proxy/main/packaging/install.sh | bash
     ```
   - **Dev Containers**: Add the [`databricks-mcp` Dev Container Feature](https://github.com/armckinney/containers/tree/main/features/src/databricks-mcp) from [`armckinney/containers`](https://github.com/armckinney/containers) (installs both `databricks` CLI v0.200+ and `databricks-mcp-proxy`):
     ```jsonc
     {
       "features": {
         "https://github.com/armckinney/containers/releases/latest/download/devcontainer-feature-databricks-mcp.tgz": {
           "databricksCliVersion": "latest",
           "databricksMcpProxyVersion": "latest"
         }
       }
     }
     ```
2. Install the modern Go **`databricks` CLI** (`v0.200+`) and authenticate via OAuth (or configure any Databricks Unified Auth provider):
   ```bash
   databricks auth login --host https://<WORKSPACE_HOST>
   ```
3. Verify effective grants (`EXECUTE` on `mcp_service` `system.ai.genie_one_mcp`):
   ```bash
   databricks grants get-effective mcp_service system.ai.genie_one_mcp
   ```
4. Verify resolved configuration:
   ```bash
   databricks-mcp-proxy check --service system.ai.genie_one_mcp
   ```
5. Verify tool discovery in your agent (e.g., `/mcp` in `agy` → `unity-ontology_uo`).

For full setup instructions and the optional **local Unity Catalog OSS (`ontology` branch)** override (`DATABRICKS_MCP_URL`), see [`plugins/unity-ontology/README.md`](../../plugins/unity-ontology/README.md).
