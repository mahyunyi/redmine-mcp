from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Optional
from urllib.parse import quote, urlparse

import httpx
from fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

# ----------------------------
# Config
# ----------------------------

DEFAULT_HOST = os.getenv("MCP_HOST", "127.0.0.1")
DEFAULT_PORT = int(os.getenv("MCP_PORT", "6767"))
DEFAULT_PATH = os.getenv("MCP_PATH", "/mcp")

# Comma-separated extra origins; example:
# ALLOWED_ORIGINS="https://claude.company.com,http://localhost:1234"
EXTRA_ALLOWED_ORIGINS = {
    o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()
}

# Redmine config
REDMINE_BASE_URL = os.environ.get("REDMINE_BASE_URL", "").rstrip("/")
REDMINE_API_KEY = os.environ.get("REDMINE_API_KEY", "")
REDMINE_VERIFY_SSL = os.getenv("REDMINE_VERIFY_SSL", "1").lower() not in {"0", "false", "no"}
DEFAULT_SEARCH_SCOPE = os.getenv("REDMINE_SEARCH_SCOPE", "all")  # all | my_project | subprojects
REDMINE_BASIC_USER = os.getenv("REDMINE_BASIC_USER", "")
REDMINE_BASIC_PASS = os.getenv("REDMINE_BASIC_PASS", "")


# Hard safety: do not start without required config
if not REDMINE_BASE_URL or not REDMINE_API_KEY:
    # This is module-level so container logs show the reason immediately.
    raise RuntimeError("Missing REDMINE_BASE_URL or REDMINE_API_KEY env var.")


def _enc(s: str) -> str:
    # URL-encode wiki titles (handles spaces/symbols safely)
    return quote(str(s), safe="")


@dataclass(frozen=True)
class RedmineClient:
    base_url: str
    api_key: str
    verify_ssl: bool = True
    timeout_s: float = 30.0

    def __post_init__(self):
        # dataclass is frozen; keep http client as separate global instance below.
        pass


_http = httpx.Client(
    base_url=REDMINE_BASE_URL,
    headers={"X-Redmine-API-Key": REDMINE_API_KEY},
    auth=(REDMINE_BASIC_USER, REDMINE_BASIC_PASS) if REDMINE_BASIC_USER and REDMINE_BASIC_PASS else None,
    timeout=30.0,
    verify=REDMINE_VERIFY_SSL,
)

redmine = RedmineClient(
    base_url=REDMINE_BASE_URL,
    api_key=REDMINE_API_KEY,
    verify_ssl=REDMINE_VERIFY_SSL,
)


def _get_json(path: str, params: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    r = _http.get(path, params=params)
    r.raise_for_status()
    return r.json()


# ----------------------------
# MCP server (read-only tools)
# ----------------------------

mcp = FastMCP("redmine-wiki (read-only)")


@mcp.tool()
def search_wiki(
    q: str,
    scope: str = DEFAULT_SEARCH_SCOPE,
    titles_only: bool = False,
    all_words: bool = False,
    limit: int = 25,
    offset: int = 0,
) -> dict[str, Any]:
    """
    Search Redmine and return wiki-page hits.
    Backed by Redmine Search API: GET /search.json?q=...&wiki_pages=1
    """
    params = {
        "q": q,
        "wiki_pages": 1,
        "scope": scope,
        "titles_only": 1 if titles_only else 0,
        "all_words": 1 if all_words else 0,
        "limit": max(1, min(limit, 100)),
        "offset": max(0, offset),
    }

    data = _get_json("/search.json", params=params)

    results = data.get("results") or []
    # best-effort ensure wiki only
    results = [
        r for r in results
        if isinstance(r, dict) and "wiki" in str(r.get("type", "")).lower()
    ]

    return {
        "total_count": data.get("total_count"),
        "offset": data.get("offset"),
        "limit": data.get("limit"),
        "results": results,
    }


@mcp.tool()
def list_wiki_pages(project: str) -> dict[str, Any]:
    """
    List all wiki pages in a project:
    GET /projects/:project/wiki/index.json
    """
    data = _get_json(f"/projects/{_enc(project)}/wiki/index.json")
    return data


@mcp.tool()
def get_wiki_page(
    project: str,
    title: str,
    include_attachments: bool = True,
    version: Optional[int] = None,
    max_chars: int = 20000,
) -> dict[str, Any]:
    """
    Fetch a wiki page:
      GET /projects/:project/wiki/:title.json
    Or an old version:
      GET /projects/:project/wiki/:title/:version.json
    Supports ?include=attachments.
    """
    base = f"/projects/{_enc(project)}/wiki/{_enc(title)}"
    if version is not None:
        base = f"{base}/{int(version)}"

    params = {"include": "attachments"} if include_attachments else None
    data = _get_json(f"{base}.json", params=params)

    page = data.get("wiki_page", data)

    text = page.get("text") or ""
    truncated = False
    if isinstance(text, str) and len(text) > max_chars:
        page["text"] = text[:max_chars]
        truncated = True

    page["_text_truncated"] = truncated
    page["_source"] = f"{REDMINE_BASE_URL}/projects/{project}/wiki/{title}"
    return page


@mcp.tool()
def get_attachment_meta(attachment_id: int) -> dict[str, Any]:
    """
    GET /attachments/:id.json
    The response includes content_url for downloading the actual file.
    """
    return _get_json(f"/attachments/{int(attachment_id)}.json")


# ----------------------------
# HTTP app + Origin validation middleware
# ----------------------------

def _is_allowed_origin(origin: str) -> bool:
    """
    Spec requirement: validate Origin header to mitigate DNS rebinding.
    We allow:
      - localhost / 127.0.0.1 / ::1 (any port)
      - anything explicitly listed in ALLOWED_ORIGINS
    """
    if origin in EXTRA_ALLOWED_ORIGINS:
        return True

    try:
        o = urlparse(origin)
    except Exception:
        return False

    host = (o.hostname or "").lower()
    return host in {"localhost", "127.0.0.1", "::1"}


app = mcp.http_app(path=DEFAULT_PATH)  # FastAPI app mounted at /mcp (customizable)


class OriginGuardMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        origin = request.headers.get("origin")
        # Spec: MUST validate Origin on incoming connections; reject if present+invalid.
        if origin and not _is_allowed_origin(origin):
            return JSONResponse(
                status_code=403,
                content={"error": "Forbidden: invalid Origin"},
            )
        return await call_next(request)


async def healthz(request):
    return JSONResponse({"ok": True})


app.add_middleware(OriginGuardMiddleware)
app.add_route("/healthz", healthz, methods=["GET"])


def run():
    print(f"[redmine-wiki-mcp] base_url={REDMINE_BASE_URL} verify_ssl={REDMINE_VERIFY_SSL}")
    print(f"[redmine-wiki-mcp] api_key_loaded={bool(REDMINE_API_KEY)}")
    import uvicorn
    uvicorn.run(app, host=DEFAULT_HOST, port=DEFAULT_PORT)


__all__ = ["app", "run"]
