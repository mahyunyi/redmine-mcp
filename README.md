# redmine-wiki-mcp

Read-only MCP server for Redmine Wiki and local markdown indices.

This project exposes Redmine wiki data as MCP tools so clients like Claude Code can query wiki pages, attachments, and local index files.

## What This Server Does

The server provides two data paths:

1. Live Redmine API data (current wiki content).
2. Local `indices/*.md` summaries (faster discovery/navigation).

It includes:

1. Read-only Redmine access via API key (and optional Basic Auth).
2. Filter for deleted wiki pages marked with trash-can prefixes.
3. Case-insensitive wiki page lookup fallback in `get_wiki_page`.
4. Origin validation middleware for HTTP requests.

## MCP Tools

1. `list_wiki_pages(project)`
Returns all active wiki pages for a project (deleted markers excluded).

2. `get_wiki_page(project, title, include_attachments=True, version=None, max_chars=20000)`
Returns a single wiki page body. On 404, retries with case-insensitive title resolution.

3. `get_attachment_meta(attachment_id)`
Returns metadata for one Redmine attachment (`content_url`, filename, etc.).

4. `list_index_sections(project)`
Returns H2 section headings from `indices/<project>.md`.

5. `get_index_section(project, section, max_chars=12000)`
Returns one section body from the local index file.

6. `get_index_chunk(project, offset=0, max_chars=12000)`
Returns a raw chunk from local index markdown.

## Project Structure

```text
src/redmine_wiki_mcp/server.py   # MCP server + tools
src/redmine_wiki_mcp/cli.py      # CLI client for calling MCP tools
indices/                          # Local summary markdown files
docker-compose.yml
Dockerfile
```

## Requirements

1. Python 3.11+
2. Redmine URL and read-only API key
3. Optional: Docker / Docker Desktop

## Configuration

Copy `.env.example` to `.env` and set required values.

```bash
cp .env.example .env
```

Required:

1. `REDMINE_BASE_URL` (example: `https://redmine.example.com`)
2. `REDMINE_API_KEY` (read-only preferred)

Optional:

1. `REDMINE_VERIFY_SSL` (`1` or `0`)
2. `REDMINE_BASIC_USER`
3. `REDMINE_BASIC_PASS`
4. `INDEX_DIR` (defaults to `./indices` when available)
5. `MCP_HOST` (default `127.0.0.1`)
6. `MCP_PORT` (default `6767`)
7. `MCP_PATH` (default `/mcp`)
8. `ALLOWED_ORIGINS` (comma-separated list for browser-origin allowlist)

## Setup and Run

### Option A: Docker (Linux/macOS/Windows)

Works the same on all OSes with Docker installed.

```bash
docker compose up --build -d
```

Server endpoints:

1. MCP: `http://127.0.0.1:6767/mcp`
2. Health check: `http://127.0.0.1:6767/healthz`

Stop:

```bash
docker compose down
```

### Option B: Local (Linux/macOS)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e .
set -a
source .env
set +a
redmine-wiki-mcp
```

### Option C: Local (Windows PowerShell)

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -e .
Copy-Item .env.example .env
```

Set env vars in the current shell (or use your own secret manager):

```powershell
$env:REDMINE_BASE_URL = "https://redmine.example.com"
$env:REDMINE_API_KEY = "YOUR_READONLY_KEY"
$env:MCP_HOST = "127.0.0.1"
$env:MCP_PORT = "6767"
$env:MCP_PATH = "/mcp"
redmine-wiki-mcp
```

## Using the CLI Tool Client

This repo includes a CLI wrapper that sends MCP tool requests over HTTP:

```bash
redmine-wiki-mcp-cli --server-url http://127.0.0.1:6767/mcp list-tools
```

Examples:

```bash
# Live Redmine tools
redmine-wiki-mcp-cli --server-url http://127.0.0.1:6767/mcp list-wiki-pages --project version9
redmine-wiki-mcp-cli --server-url http://127.0.0.1:6767/mcp get-wiki-page --project version9 --title Workflow
redmine-wiki-mcp-cli --server-url http://127.0.0.1:6767/mcp get-attachment-meta --attachment-id 12345

# Local index tools
redmine-wiki-mcp-cli --server-url http://127.0.0.1:6767/mcp list-index-sections --project version9
redmine-wiki-mcp-cli --server-url http://127.0.0.1:6767/mcp get-index-section --project version9 --section "Specifications — Auctions, VIR & Simulcast"
redmine-wiki-mcp-cli --server-url http://127.0.0.1:6767/mcp get-index-chunk --project version9 --offset 0 --max-chars 12000
```

Common CLI flags:

1. `--timeout 30`
2. `--raw` (print full MCP `CallToolResult`)

## Recommended Usage Flow

For fast topic discovery:

1. `list_index_sections`
2. `get_index_section`
3. Select candidate page titles

For authoritative content:

1. `get_wiki_page` per selected title
2. `get_attachment_meta` for attachment IDs from page results

For broad title matching:

1. `list_wiki_pages`
2. Filter titles client-side (for example by `vir`, `api`, etc.)

## Troubleshooting

1. Error: `No index file found for project ... at /usr/local/lib/python3.12/indices/...`
Set `INDEX_DIR` explicitly (Docker compose already sets `/app/indices`), then restart.

2. Error: tool result exceeds max tokens in client
This is client output-size limiting, not necessarily server failure. Use:
`get_index_section`, `get_index_chunk`, or run `redmine-wiki-mcp-cli` and filter locally.

3. Error: `Forbidden: invalid Origin`
Set `ALLOWED_ORIGINS` to include your client origin, or use localhost origins.

4. Error: DNS / connection failures to Redmine
Check network access from runtime environment, `REDMINE_BASE_URL`, SSL setting, and credentials.

## Security Notes

1. Use a read-only Redmine API key (API calls here are only read-only, but that is for added security).
2. Do not commit `.env` with real credentials.
3. Keep `REDMINE_VERIFY_SSL=1` in production unless you have a known internal-cert requirement.

