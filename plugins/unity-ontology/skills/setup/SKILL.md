---
name: setup
description: >-
  Installs and verifies the `databricks-mcp-proxy` binary on the host machine
  and validates Databricks Unified Auth and Unity Catalog grants for the Unity
  Ontology MCP server (`uo`). Activate when setting up the `unity-ontology`
  plugin, installing or upgrading `databricks-mcp-proxy`, or troubleshooting
  Databricks MCP connectivity.
---

# Unity Ontology MCP Setup (`databricks-mcp-proxy`)

Install `databricks-mcp-proxy` on the host `PATH` (when not already present) and verify Databricks authentication and Unity Catalog grants for `system.ai.genie_one_mcp`.

## Setup Flow

```mermaid
flowchart TD
    Start["1. Check PATH for databricks-mcp-proxy"] --> Exists{"Already installed?"}
    Exists -- "Yes (and not upgrading)" --> CheckCLI["2. Verify databricks CLI & auth"]
    Exists -- "No (or user requested upgrade)" --> Install["Install via packaging/install.sh"]
    Install --> VerifyBin["Verify databricks-mcp-proxy version on PATH"]
    VerifyBin --> CheckCLI
    CheckCLI --> Preflight["3. Run databricks-mcp-proxy check --service system.ai.genie_one_mcp"]
    Preflight --> OK{"Resolved?"}
    OK -- "No" --> Login["Guide databricks auth login"]
    OK -- "Yes" --> Grants["4. Verify EXECUTE grant on system.ai.genie_one_mcp"]
```

## Procedure

1. **Check whether `databricks-mcp-proxy` is already installed**:
   ```bash
   command -v databricks-mcp-proxy && databricks-mcp-proxy version
   ```
   - If already installed on `PATH`, **do not reinstall** unless the user explicitly asked to upgrade or reinstall.
   - If missing (or upgrading) on a host machine, install via the upstream release installer:
     ```bash
     curl -sSL https://raw.githubusercontent.com/armckinney/databricks-mcp-proxy/main/packaging/install.sh | bash
     ```
   - For Dev Containers, recommend adding the [`databricks-mcp` Dev Container Feature](https://github.com/armckinney/containers/tree/main/features/src/databricks-mcp) (`https://github.com/armckinney/containers/releases/latest/download/devcontainer-feature-databricks-mcp.tgz`) to `.devcontainer/devcontainer.json` instead of manual container installs.
   - Confirm `databricks-mcp-proxy version` works on `PATH`. If installed to `~/.local/bin` and that directory is not on `PATH`, show the exact shell export line to add it.

2. **Check Databricks CLI (for interactive U2M OAuth)**:
   ```bash
   databricks --version
   ```
   - Confirm the modern Go CLI (`v0.200+`) is installed when using `databricks auth login`. (OAuth M2M / PAT / cloud-native Databricks Unified Auth users do not require the CLI.)

3. **Run preflight target & auth resolution**:
   ```bash
   databricks-mcp-proxy check --service system.ai.genie_one_mcp
   ```
   - If authentication or host resolution fails, guide the user to authenticate:
     ```bash
     databricks auth login --host https://<WORKSPACE_HOST>
     ```
   - If multiple profiles exist in `~/.databrickscfg` with no `[DEFAULT]`, instruct the user to export `DATABRICKS_CONFIG_PROFILE`.

4. **Verify effective Unity Catalog grants**:
   ```bash
   databricks grants get-effective mcp_service system.ai.genie_one_mcp
   ```
   - Confirm `EXECUTE` appears in the effective privilege list (along with `USE CATALOG` on `system` and `USE SCHEMA` on `system.ai`).

5. **Reload MCP in the agent harness**:
   - Tell the user to reload MCP or start a fresh session (e.g., `/mcp` in `agy`) and confirm server `uo` exposes `ontology_search`, `ontology_get_asset_info`, `ontology_list_domains`, `ontology_create_page`, and `ontology_submit_feedback`.
