# `unity-ontology` Plugin

Reusable multi-harness plugin bundling the **Databricks Unity Ontology** MCP server (`databricks-uo`, targeting Databricks Genie One MCP over Streamable HTTP via `uvx uc-mcp-proxy` with Databricks CLI OAuth) and the **`unity-ontology` Agent Skill** for reliable domain grounding and safe knowledge capture.

## Connection Flow

```mermaid
flowchart LR
    Agent["AI Agent Harness"] -- "stdio" --> Launcher["scripts/databricks-uo-mcp.py"]
    Launcher -- "exec uvx uc-mcp-proxy" --> Proxy["uc-mcp-proxy (Databricks CLI OAuth)"]
    Proxy -- "Streamable HTTP" --> Genie["Databricks Genie One MCP (system.ai.genie_one_mcp)"]
    Proxy -. "optional fallback" .-> OSS["Local Unity Catalog OSS (/mcp/ontology)"]
```

No workspace hosts, workspace IDs, personal access tokens (PATs), or user credentials are stored in this plugin. All connection parameters resolve at runtime from environment variables (and optionally your local `~/.databrickscfg` profile).

## Prerequisites

| Tool | Purpose | Install / Verify |
| :--- | :--- | :--- |
| **Databricks CLI** (`databricks`) | OAuth U2M login and Unity Catalog grant checks | `databricks --version` |
| **uv** (`uv` / `uvx`) | Runs `uc-mcp-proxy` on demand via `uvx` | `uvx --version` ([install uv](https://docs.astral.sh/uv/)) |
| **Python 3** (`python3`) | Runs the cross-harness stdio launcher (`>= 3.9`) | `python3 --version` |

## Setup & Preflight

### 1. Authenticate a Databricks CLI Profile (OAuth)

```bash
databricks auth login --host https://<WORKSPACE_HOST> --profile <PROFILE>
```

This stores the workspace host and OAuth session for `<PROFILE>` in `~/.databrickscfg` (no PAT required).

### 2. Verify Effective Unity Catalog Grants

Your user or group needs `EXECUTE` on the `mcp_service` securable `system.ai.genie_one_mcp` (along with `USE CATALOG` on `system` and `USE SCHEMA` on `system.ai`):

```bash
databricks grants get-effective mcp_service system.ai.genie_one_mcp --profile <PROFILE>
```

To inspect grants for a specific principal:

```bash
databricks grants get-effective mcp_service system.ai.genie_one_mcp \
  --principal <USER_OR_GROUP> \
  --profile <PROFILE>
```

Confirm `EXECUTE` appears in the effective privilege list. If missing, ask a metastore/catalog administrator to grant `EXECUTE` on `mcp_service` `system.ai.genie_one_mcp`.

### 3. Configure Workspace Parameters

Export the workspace parameters in your shell profile (or project environment) before starting your agent harness:

| Environment Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `DATABRICKS_HOST` | Conditional | `host` from `~/.databrickscfg` | Workspace hostname or `https://` URL (e.g., `my-workspace.cloud.databricks.com`). Optional if already set under `[<PROFILE>]` in `~/.databrickscfg`. |
| `DATABRICKS_WORKSPACE_ID` | Yes (Genie One) | — | Numeric workspace/org ID passed as `?o=<WORKSPACE_ID>`. |
| `DATABRICKS_CONFIG_PROFILE` | No | `DEFAULT` | Databricks CLI profile name passed to `uc-mcp-proxy --profile`. |
| `UNITY_ONTOLOGY_MCP_URL` | No | — | Explicit MCP endpoint URL override (e.g., local Unity Catalog OSS fallback). |

Example shell configuration:

```bash
export DATABRICKS_HOST="my-workspace.cloud.databricks.com"
export DATABRICKS_WORKSPACE_ID="1234567890123456"
export DATABRICKS_CONFIG_PROFILE="my-profile"
```

At runtime, the launcher executes:

```bash
uvx uc-mcp-proxy \
  --url "https://<WORKSPACE_HOST>/ai-gateway/mcp-services/system.ai.genie_one_mcp?o=<WORKSPACE_ID>" \
  --profile "<DATABRICKS_PROFILE>"
```

### 4. Run Preflight Verification

Verify prerequisites and inspect the resolved command without starting the proxy:

```bash
python3 scripts/databricks-uo-mcp.py --check
```

### 5. Verify Tool Discovery in Your Agent

- **Google Antigravity (`agy`)**: Run `/mcp` inside an `agy` session and verify `databricks-uo` is connected and exposes the five Unity Ontology tools:
  - `ontology_search`
  - `ontology_get_asset_info`
  - `ontology_list_domains`
  - `ontology_create_page`
  - `ontology_submit_feedback`
- **Codex / Copilot / Claude Code**: Start a session with the environment variables exported above and confirm `databricks-uo` appears in the harness MCP server list.

## Optional Fallback: Local Unity Catalog OSS (`ontology` Branch)

When developing or testing against a local **Unity Catalog OSS** server running the `ontology` branch at `http://localhost:8080/api/2.1/unity-catalog/mcp/ontology`:

### Option A: Override via `UNITY_ONTOLOGY_MCP_URL` (Works Across All Harnesses)

```bash
export UNITY_ONTOLOGY_MCP_URL="http://localhost:8080/api/2.1/unity-catalog/mcp/ontology"
unset DATABRICKS_CONFIG_PROFILE
```

When `UNITY_ONTOLOGY_MCP_URL` points to `localhost` / `127.0.0.1` and `DATABRICKS_CONFIG_PROFILE` is unset, the launcher omits `--profile` and proxies directly to the local endpoint via `uvx uc-mcp-proxy --url http://localhost:8080/api/2.1/unity-catalog/mcp/ontology`.

### Option B: Direct Streamable HTTP Client Entry (Bypassing `uc-mcp-proxy`)

For harnesses that connect directly to Streamable HTTP MCP endpoints (such as Antigravity `~/.gemini/config/mcp_config.json`), you can point a local server entry straight at the OSS endpoint:

```json
{
  "mcpServers": {
    "databricks-uo-local": {
      "url": "http://localhost:8080/api/2.1/unity-catalog/mcp/ontology"
    }
  }
}
```

## Bundled Components

| Component | Path | Summary |
| :--- | :--- | :--- |
| **MCP Configs** | [`mcp.json`](mcp.json), [`.mcp.json`](.mcp.json), [`mcp_config.json`](mcp_config.json) | Declares the `databricks-uo` stdio server across Antigravity, Copilot, Codex, and Claude Code. |
| **MCP Launcher** | [`scripts/databricks-uo-mcp.py`](scripts/databricks-uo-mcp.py) | Resolves env vars / `~/.databrickscfg`, supports `--check`, and `exec`s `uvx uc-mcp-proxy`. |
| **Skill** | [`skills/unity-ontology/SKILL.md`](skills/unity-ontology/SKILL.md) | Enforces search-first grounding, full asset reads with citations, feedback submission, and safe duplicate-checked draft capture. |
