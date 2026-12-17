---
name: ontology
description: >-
  Grounds answers in Databricks Unity Ontology via MCP and captures new
  organizational knowledge safely. Activate whenever a prompt asks about or
  depends on domain definitions, business rules, metrics or KPIs, acronyms,
  entities, authoritative data sources, dataset caveats, or saving corrected
  definitions and reusable rules to the ontology. Do NOT activate for general
  coding, language syntax, library API usage, refactoring, or debugging tasks
  that do not involve organizational domain semantics or data assets.
---

# Unity Ontology Grounding & Knowledge Capture

Use the **Unity Ontology MCP** (`uo`, powered by `databricks-mcp-proxy`) to ground domain answers in authoritative organizational definitions and capture new knowledge as reviewable drafts.

## Workflow Overview

```mermaid
flowchart TD
    Prompt["User Prompt"] --> Intent{"Read or Save?"}
    Intent -- "Domain term, metric, rule, or caveat" --> Search["1. ontology_search"]
    Search --> Hits{"Relevant hits?"}
    Hits -- "Yes" --> Detail["2. ontology_get_asset_info (top hits)"]
    Detail --> Answer["3. Answer with page/snippet citations"]
    Answer --> Feedback["4. ontology_submit_feedback (skip if read-only)"]
    Hits -- "No" --> Gap["State no ontology entry found; do not guess"]

    Intent -- "Save corrected definition or rule" --> DupCheck["1. ontology_search (check duplicates)"]
    DupCheck --> DomainCheck{"Domain specified?"}
    DomainCheck -- "No" --> ListDomains["2. ontology_list_domains & ask user"]
    DomainCheck -- "Yes" --> Sanitize["3. Strip secrets, tokens, PII"]
    ListDomains --> Sanitize
    Sanitize --> Create["4. ontology_create_page (draft for review)"]
```

## MCP Tool Reference

| Tool | Role | When to Call |
| :--- | :--- | :--- |
| `ontology_search` | Search ontology pages, assets, and rules | First step for every domain lookup **and** duplicate check before creating a page |
| `ontology_get_asset_info` | Retrieve full page or asset details | Immediately after `ontology_search` for top relevant hits—never rely on search snippets alone |
| `ontology_list_domains` | List available ontology domains | Before `ontology_create_page` whenever the user has not specified a target domain |
| `ontology_create_page` | Create a concise draft ontology page | Only when the user asks to save a definition/rule, after duplicate check, domain selection, and PII/secret check |
| `ontology_submit_feedback` | Report result usage and usefulness | After answering with ontology context to close the feedback loop (skip in read-only sessions) |

## Read & Grounding Procedure

Follow these steps whenever a prompt references a domain concept, business rule, metric/KPI, acronym, entity, authoritative table/source, or dataset caveat:

1. **Ground before answering**: Call `ontology_search` first with targeted domain terms or metric names. Never guess definitions, metric formulas, ownership, or caveats from general training knowledge.
   - If `ontology_search` returns no relevant results, retry once with a broader synonym or acronym expansion; if still empty, state explicitly that Unity Ontology has no matching entry rather than inventing one.
2. **Read full context**: For the top relevant hits, call `ontology_get_asset_info` to inspect the full page/asset details (exact calculation logic, edge cases, caveats, owners, and authoritative tables) instead of relying solely on search snippets.
   - Cite the ontology page titles/IDs and relevant snippets used to construct your answer.
   - Flag any conflicting definitions or freshness caveats surfaced in the asset details.
3. **Close the feedback loop**: After answering with ontology context, call `ontology_submit_feedback` to report which results were used and how useful they were.
   - Skip `ontology_submit_feedback` if the connection or session is read-only or if feedback submission is disabled.

## Safe Knowledge Capture Procedure

Follow these steps only when the user explicitly asks to save a corrected definition, business rule, metric, or data caveat:

1. **Check for duplicates first**: Call `ontology_search` with the proposed term, metric, or rule topic. If an authoritative page already exists, surface it to the user and confirm whether they still want a new draft or want to note an update against the existing entry.
2. **Confirm target domain**: If the user did not specify a domain, call `ontology_list_domains` and ask the user which domain to target before calling `ontology_create_page`.
3. **Verify content safety (strict guardrail)**: Before writing anything, confirm the draft contains **zero** secrets, API keys, tokens, passwords, credentials, connection strings, or personal data (PII such as emails, phone numbers, SSNs, or individual customer records). Redact or refuse to write prohibited content.
4. **Create a reviewable draft**: Call `ontology_create_page` with a clear, concise draft structured for human review (definition/rule, scope, authoritative source, and caveats) and report the created draft title/ID and domain back to the user.

## Out of Scope (Do Not Activate)

Do not invoke Unity Ontology MCP tools for general programming syntax, standard library or framework usage, local refactoring, unit test mechanics, or generic debugging that does not depend on organizational business definitions, metrics, or dataset caveats.
