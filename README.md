# redmine-wiki-mcp

Read-only MCP server for Redmine Wiki and local markdown indices.

## Packaging Model

This project is packaged for **local clone + local Docker build**.

1. No PyPI publishing.
2. No Docker registry publishing.
3. Claude Code launches the server via `docker run` in stdio mode.

## What This Server Does

The server provides two data paths:

1. Live Redmine API data (current wiki and issue content).
2. Local `indices/*.md` summaries for faster discovery/navigation.

## Requirements

1. Docker
2. Claude Code CLI (`claude`)
3. Redmine URL and read-only API key
4. Local clone of this repository

## Configuration

Copy `.env.example` to `.env` and set required values:

```bash
cp .env.example .env
```

Use plain `KEY=value` entries (no wrapping quotes) for Docker `--env-file` compatibility.

Required:

1. `REDMINE_BASE_URL`
2. `REDMINE_API_KEY`

Optional:

1. `REDMINE_VERIFY_SSL` (`1` or `0`)
2. `REDMINE_BASIC_USER`
3. `REDMINE_BASIC_PASS`
4. `INDEX_DIR` (defaults to `./indices` when available)
5. `ALLOWED_ORIGINS` (for HTTP mode origin allowlist)
6. `MCP_HOST`, `MCP_PORT`, `MCP_PATH` (HTTP mode defaults)

## Claude Code Quickstart

### Linux/macOS

```bash
./scripts/setup-claude-mcp.sh
claude mcp list
```

### Windows PowerShell

```powershell
.\scripts\setup-claude-mcp.ps1
claude mcp list
```

What the setup script does:

1. Validates `docker` and `claude` are installed.
2. Validates `.env` and required keys.
3. Builds `redmine-wiki-mcp:local`.
4. Registers MCP server `redmine-wiki-mcp` in Claude Code.

## Update or Remove Registration

Re-run setup to update idempotently:

```bash
./scripts/setup-claude-mcp.sh
```

Remove registration:

```bash
./scripts/setup-claude-mcp.sh --remove
```

PowerShell remove:

```powershell
.\scripts\setup-claude-mcp.ps1 -Remove
```

## Runtime Commands

The default command now starts stdio transport:

```bash
redmine-wiki-mcp
```

Explicit commands:

```bash
redmine-wiki-mcp serve stdio
redmine-wiki-mcp serve http --host 127.0.0.1 --port 6767 --path /mcp
```

## Optional HTTP Mode (Daemon-style)

Use Docker Compose when you want a persistent HTTP endpoint:

```bash
docker compose up --build -d
```

Endpoints:

1. MCP: `http://127.0.0.1:6767/mcp`
2. Health: `http://127.0.0.1:6767/healthz`

Stop:

```bash
docker compose down
```

Manual Docker run (HTTP mode):

```bash
docker build -t redmine-wiki-mcp:local .
docker run --rm -p 127.0.0.1:6767:6767 --env-file .env redmine-wiki-mcp:local \
  redmine-wiki-mcp serve http --host 0.0.0.0 --port 6767 --path /mcp
```

## MCP Tools

1. `list_wiki_pages(project)`
2. `get_wiki_page(project, title, include_attachments=True, version=None, max_chars=20000)`
3. `get_attachment_meta(attachment_id)`
4. `get_issue(issue_id, include_journals=True, include_attachments=True, max_description_chars=20000, max_journal_chars=4000, max_journals=50)`
5. `list_index_sections(project)`
6. `get_index_section(project, section, max_chars=12000)`
7. `get_index_chunk(project, offset=0, max_chars=12000)`

`get_issue` includes computed fields:
- `commit_name`: `Issue <id> - <subject>`
- `branch_name`: `<tracker-segment>/<id>/<subject-slug>` (for example `bug/123/fix-login`)

## Troubleshooting

1. `Missing required environment variable(s)`:
Ensure `.env` has `REDMINE_BASE_URL` and `REDMINE_API_KEY`.

2. `No index file found for project ...`:
Set `INDEX_DIR` explicitly or ensure `indices/<project>.md` exists.

3. `Forbidden: invalid Origin` (HTTP mode):
Set `ALLOWED_ORIGINS` to include the client origin.

4. Claude registration conflicts:
Re-run setup script; it removes and re-adds the MCP entry.

## Security Notes

1. Use a read-only Redmine API key.
2. Do not commit `.env` with real credentials.
3. Keep `REDMINE_VERIFY_SSL=1` in production unless you have known internal cert requirements.
