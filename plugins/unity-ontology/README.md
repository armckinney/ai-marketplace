# `unity-ontology` Plugin

Reusable multi-harness plugin bundling the **Databricks Unity Ontology** MCP server (`uo`, powered by [`armckinney/databricks-mcp-proxy`](https://github.com/armckinney/databricks-mcp-proxy)) and two focused skills: **`ontology`** for domain grounding/knowledge capture and **`setup`** for host installation and preflight verification.

## Connection Flow

```mermaid
flowchart LR
    Agent["AI Agent Harness"] -- "stdio" --> Proxy["databricks-mcp-proxy (Go binary on PATH)"]
    Proxy -- "Streamable HTTP + Databricks Unified Auth + MCP-Protocol-Version" --> Genie["Unity Gateway MCP (system.ai.genie_one_mcp)"]
    Proxy -. "DATABRICKS_MCP_URL" .-> OSS["Local Unity Catalog OSS (/mcp/ontology)"]
```

No workspace hosts, workspace IDs, personal access tokens (PATs), or user credentials are stored in this plugin. `databricks-mcp-proxy` uses the official **Databricks SDK for Go** (`databricks-sdk-go`) Unified Authentication, automatically picking up your active `databricks auth login` OAuth session, M2M credentials, PAT, or cloud-native identity.

## Prerequisites

| Tool | Purpose | Install / Verify |
| :--- | :--- | :--- |
| **`databricks-mcp-proxy`** | Generic Go stdio ↔ Streamable HTTP MCP proxy | `curl -sSL https://raw.githubusercontent.com/armckinney/databricks-mcp-proxy/main/packaging/install.sh \| bash` (or Dev Container Feature [`databricks-mcp`](https://github.com/armckinney/containers/tree/main/features/src/databricks-mcp)) |
| **Databricks CLI** (`databricks` v0.200+) | Interactive U2M OAuth login (`databricks auth login`) and UC grant checks *(optional when using OAuth M2M / PAT / cloud-native auth)* | `databricks --version` |

No Python, `uv`, or `uvx` installation is required.

## Setup & Preflight

You can run the bundled `/unity-ontology:setup` skill to check `PATH`, install `databricks-mcp-proxy` if missing, and validate your setup automatically—or run the steps manually below.

### 1. Install `databricks-mcp-proxy`

#### Option A: Host Machine

```bash
curl -sSL https://raw.githubusercontent.com/armckinney/databricks-mcp-proxy/main/packaging/install.sh | bash
databricks-mcp-proxy version
```

#### Option B: Dev Container Feature

Inside Dev Containers, install both the modern Go `databricks` CLI (`v0.200+`) and `databricks-mcp-proxy` via the [`databricks-mcp` Dev Container Feature](https://github.com/armckinney/containers/tree/main/features/src/databricks-mcp) in [`armckinney/containers`](https://github.com/armckinney/containers):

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

See the [feature README](https://github.com/armckinney/containers/tree/main/features/src/databricks-mcp#sharing-databricks-cli-oauth-sessions) for mounting host `~/.databrickscfg` / `~/.databricks` or forwarding OAuth callback port `8020`.

### 2. Authenticate a Databricks Profile (OAuth U2M)

```bash
databricks auth login --host https://<WORKSPACE_HOST>
```

This stores the workspace host and OAuth session in `~/.databrickscfg` / `~/.databricks` (no PAT required).

### 3. Verify Effective Unity Catalog Grants

Your user or group needs `EXECUTE` on the `mcp_service` securable `system.ai.genie_one_mcp` (along with `USE CATALOG` on `system` and `USE SCHEMA` on `system.ai`):

```bash
databricks grants get-effective mcp_service system.ai.genie_one_mcp
```

Confirm `EXECUTE` appears in the effective privilege list. If missing, ask a metastore/catalog administrator to grant `EXECUTE` on `mcp_service` `system.ai.genie_one_mcp`.

### 4. Configure Workspace Overrides (Optional — Zero-Config by Default)

`databricks-mcp-proxy` uses standard Databricks Unified Auth environment variables:

| Environment Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `DATABRICKS_CONFIG_PROFILE` | Only when selecting a non-`DEFAULT` profile | `DEFAULT` | Databricks CLI profile name in `~/.databrickscfg`. |
| `DATABRICKS_HOST` | No | Active profile host | Workspace hostname or `https://` URL override. |
| `DATABRICKS_WORKSPACE_ID` | No | Auto-resolved via SDK `CurrentWorkspaceID` (cached in `~/.cache/databricks-mcp-proxy/cache.json`) | Numeric workspace/org ID override for `?o=<WORKSPACE_ID>`. |
| `DATABRICKS_MCP_URL` | No | — | Explicit MCP endpoint URL override (e.g., local Unity Catalog OSS). |

At runtime, `databricks-mcp-proxy serve --service system.ai.genie_one_mcp` connects to:

```text
https://<WORKSPACE_HOST>/ai-gateway/mcp-services/system.ai.genie_one_mcp?o=<WORKSPACE_ID>
```

### 5. Run Preflight Verification

```bash
databricks-mcp-proxy check --service system.ai.genie_one_mcp
```

### 6. Verify Tool Discovery in Your Agent

- **Google Antigravity (`agy`)**: Run `/mcp` and verify `unity-ontology_uo` is connected and exposes the Unity Ontology tools (`ontology_search`, `ontology_get_asset_info`, `ontology_list_domains`, `ontology_create_page`, `ontology_submit_feedback`).
- **Codex / Copilot / Claude Code**: Start a session and confirm server `uo` appears in the harness MCP server list.

## Optional: Local Unity Catalog OSS (`ontology` Branch)

To point the `uo` server at a local **Unity Catalog OSS** instance without editing plugin configs:

```bash
export DATABRICKS_MCP_URL="http://localhost:8080/api/2.1/unity-catalog/mcp/ontology"
```

When `DATABRICKS_MCP_URL` targets `localhost` / `127.0.0.1` / `::1` and no explicit profile is forced, `databricks-mcp-proxy` omits auth headers automatically.

## Bundled Components

| Component | Path | Summary |
| :--- | :--- | :--- |
| **MCP Configs** | [`mcp.json`](mcp.json), [`.mcp.json`](.mcp.json), [`mcp_config.json`](mcp_config.json) | Declares the `uo` stdio server invoking `databricks-mcp-proxy serve --service system.ai.genie_one_mcp` across Antigravity, Copilot, Codex, and Claude Code. |
| **Skill: `ontology`** | [`skills/ontology/SKILL.md`](skills/ontology/SKILL.md) | Enforces search-first grounding, full asset reads with citations, feedback submission, and duplicate-checked, secret-free draft page creation. |
| **Skill: `setup`** | [`skills/setup/SKILL.md`](skills/setup/SKILL.md) | Checks `PATH` before installing `databricks-mcp-proxy` via `install.sh`, then runs preflight auth and UC grant checks. |
