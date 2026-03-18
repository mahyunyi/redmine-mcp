#!/usr/bin/env bash
set -euo pipefail

SERVER_NAME="redmine-wiki-mcp"
SCOPE="local"
REMOVE_ONLY=0

usage() {
  cat <<'EOF'
Usage: scripts/setup-claude-mcp.sh [--name NAME] [--scope local|project|user] [--remove]

Builds the local Docker image and registers this MCP server in Claude Code.
Re-running the script updates the registration idempotently.

Options:
  --name NAME     MCP server name in Claude Code (default: redmine-wiki-mcp)
  --scope SCOPE   Claude MCP scope: local, project, or user (default: local)
  --remove        Remove the MCP registration and exit
  -h, --help      Show this help
EOF
}

while (($# > 0)); do
  case "$1" in
    --name)
      SERVER_NAME="${2:-}"
      shift 2
      ;;
    --scope)
      SCOPE="${2:-}"
      shift 2
      ;;
    --remove)
      REMOVE_ONLY=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ ! "$SCOPE" =~ ^(local|project|user)$ ]]; then
  echo "Invalid --scope value: ${SCOPE}. Expected local, project, or user." >&2
  exit 1
fi

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
ENV_FILE="${REPO_ROOT}/.env"
IMAGE_TAG="redmine-wiki-mcp:local"

has_non_empty_env_var() {
  local key="$1"
  local line value

  while IFS= read -r line || [[ -n "$line" ]]; do
    [[ "$line" =~ ^[[:space:]]*# ]] && continue
    [[ "$line" =~ ^[[:space:]]*$ ]] && continue
    [[ "$line" =~ ^[[:space:]]*${key}[[:space:]]*= ]] || continue

    value="${line#*=}"
    value="${value%%#*}"
    value="${value#"${value%%[![:space:]]*}"}"
    value="${value%"${value##*[![:space:]]}"}"
    value="${value%\"}"
    value="${value#\"}"
    value="${value%\'}"
    value="${value#\'}"

    if [[ -n "$value" ]]; then
      return 0
    fi
  done < "$ENV_FILE"

  return 1
}

require_cmd claude

if [[ "$REMOVE_ONLY" -eq 1 ]]; then
  echo "Removing Claude MCP server '${SERVER_NAME}' (if present)..."
  claude mcp remove "$SERVER_NAME" >/dev/null 2>&1 || true
  echo "Done."
  exit 0
fi

require_cmd docker

if [[ ! -f "$ENV_FILE" ]]; then
  echo "Missing ${ENV_FILE}. Copy .env.example to .env and set required values first." >&2
  exit 1
fi

if ! has_non_empty_env_var "REDMINE_BASE_URL"; then
  echo "Missing or empty REDMINE_BASE_URL in ${ENV_FILE}" >&2
  exit 1
fi

if ! has_non_empty_env_var "REDMINE_API_KEY"; then
  echo "Missing or empty REDMINE_API_KEY in ${ENV_FILE}" >&2
  exit 1
fi

echo "Building Docker image ${IMAGE_TAG}..."
docker build -t "$IMAGE_TAG" "$REPO_ROOT"

echo "Removing existing Claude MCP registration '${SERVER_NAME}' (if present)..."
claude mcp remove "$SERVER_NAME" >/dev/null 2>&1 || true

echo "Registering Claude MCP server '${SERVER_NAME}' (scope: ${SCOPE})..."
claude mcp add "$SERVER_NAME" --scope "$SCOPE" -- \
  docker run --rm -i --env-file "$ENV_FILE" "$IMAGE_TAG"

echo "Registered. Current config:"
claude mcp get "$SERVER_NAME"
