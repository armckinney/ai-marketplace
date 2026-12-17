#!/usr/bin/env bash
# Reinstall/update ai-marketplace plugins in Google Antigravity CLI (agy).
# Works both from a local clone (./scripts/update-plugins.sh) and remotely via:
#   curl -fsSL https://raw.githubusercontent.com/armckinney/ai-marketplace/main/scripts/update-plugins.sh | bash

set -euo pipefail

REPO_SLUG="armckinney/ai-marketplace"
REF="main"
USE_LOCAL=0
DRY_RUN=0
DEFAULT_PLUGINS=(gyrus dev-essentials career-kit unity-ontology)
PLUGINS=()

usage() {
  cat <<'EOF'
Usage: update-plugins.sh [options] [plugin ...]

Reinstall/update ai-marketplace plugins in Google Antigravity CLI (`agy`).

Options:
  --ref <branch>   GitHub branch or tag to install from (default: main)
  --local          Install from local ./plugins/<name> in this clone
  --dry-run        Print commands without running them
  -h, --help       Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --ref)
      if [[ $# -lt 2 || -z "$2" ]]; then
        echo "Error: --ref requires a branch or tag name" >&2
        exit 1
      fi
      REF="$2"
      shift 2
      ;;
    --local)
      USE_LOCAL=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      PLUGINS+=("$@")
      break
      ;;
    -*)
      echo "Error: unknown option '$1'" >&2
      usage >&2
      exit 1
      ;;
    *)
      PLUGINS+=("$1")
      shift
      ;;
  esac
done

SCRIPT_PATH="${BASH_SOURCE[0]:-}"
REPO_ROOT=""
if [[ -n "$SCRIPT_PATH" && -f "$SCRIPT_PATH" ]]; then
  SCRIPT_DIR="$(cd "$(dirname "$SCRIPT_PATH")" && pwd)"
  if [[ -d "${SCRIPT_DIR}/../plugins" ]]; then
    REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
  fi
fi

if [[ "$USE_LOCAL" -eq 1 && -z "$REPO_ROOT" ]]; then
  echo "Error: --local requires running from a local clone of ai-marketplace" >&2
  exit 1
fi

if [[ ${#PLUGINS[@]} -eq 0 ]]; then
  if [[ -n "$REPO_ROOT" ]]; then
    for manifest in "${REPO_ROOT}"/plugins/*/plugin.json; do
      [[ -f "$manifest" ]] || continue
      PLUGINS+=("$(basename "$(dirname "$manifest")")")
    done
  else
    PLUGINS=("${DEFAULT_PLUGINS[@]}")
  fi
fi

if [[ "$DRY_RUN" -eq 0 ]] && ! command -v agy >/dev/null 2>&1; then
  echo "Error: 'agy' CLI not found on PATH." >&2
  exit 1
fi

for plugin in "${PLUGINS[@]}"; do
  if [[ "$USE_LOCAL" -eq 1 ]]; then
    target="${REPO_ROOT}/plugins/${plugin}"
    if [[ ! -d "$target" ]]; then
      echo "Error: local plugin directory not found: $target" >&2
      exit 1
    fi
  else
    target="https://github.com/${REPO_SLUG}/tree/${REF}/plugins/${plugin}"
  fi

  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "agy plugin uninstall \"${plugin}\" || true"
    echo "agy plugin install \"${target}\""
  else
    echo "Updating ${plugin}..."
    agy plugin uninstall "$plugin" >/dev/null 2>&1 || true
    agy plugin install "$target"
  fi
done

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "agy plugin list"
else
  agy plugin list
fi
