from __future__ import annotations

import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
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
REDMINE_BASIC_USER = os.getenv("REDMINE_BASIC_USER", "")
REDMINE_BASIC_PASS = os.getenv("REDMINE_BASIC_PASS", "")


def _default_index_dir() -> Path:
    """
    Resolve a practical default index directory.
    - Respect explicit INDEX_DIR if set.
    - Prefer current working directory's ./indices (works in docker WORKDIR=/app and local repo root).
    - Fallback to legacy path relative to this module for backward compatibility.
    """
    configured = os.getenv("INDEX_DIR")
    if configured:
        return Path(configured).expanduser().resolve()

    cwd_indices = (Path.cwd() / "indices").resolve()
    if cwd_indices.exists():
        return cwd_indices

    legacy = (Path(__file__).resolve().parent.parent.parent / "indices").resolve()
    return legacy


INDEX_DIR = _default_index_dir()


# Hard safety: do not start without required config
if not REDMINE_BASE_URL or not REDMINE_API_KEY:
    # This is module-level so container logs show the reason immediately.
    raise RuntimeError("Missing REDMINE_BASE_URL or REDMINE_API_KEY env var.")


def _enc(s: str) -> str:
    # URL-encode wiki titles (handles spaces/symbols safely)
    return quote(str(s), safe="")


def _is_deleted_wiki_page(page: Any) -> bool:
    """
    Redmine wiki index can include pages marked as deleted with a trash icon.
    Filter those entries out from list responses.
    """
    if not isinstance(page, dict):
        return False
    if page.get("deleted") is True:
        return True

    raw_title = page.get("title") or page.get("name") or ""
    title = unicodedata.normalize("NFKC", str(raw_title)).lstrip()
    lower = title.lower()

    # Most Redmine instances mark deleted wiki pages with a leading trash icon.
    return (
        title.startswith("\U0001F5D1")
        or lower.startswith("&#x1f5d1;")
        or lower.startswith(":wastebasket:")
    )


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


def _truncate(text: Any, max_chars: int) -> tuple[str, bool]:
    value = "" if text is None else (text if isinstance(text, str) else str(text))
    limit = max(0, int(max_chars))
    if len(value) > limit:
        return value[:limit], True
    return value, False


def _to_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _compact_named_ref(value: Any) -> Optional[dict[str, Any]]:
    if not isinstance(value, dict):
        return None
    if "id" not in value or "name" not in value:
        return None
    name = value.get("name")
    if name is None:
        return None
    return {"id": _to_int(value.get("id")), "name": str(name)}


def _resolve_wiki_title_case_insensitive(project: str, title: str) -> Optional[str]:
    """
    Resolve a wiki title by case-insensitive match using the project wiki index.
    Returns the canonical title from Redmine if found.
    """
    wanted = str(title).strip().casefold()
    if not wanted:
        return None

    data = _get_json(f"/projects/{_enc(project)}/wiki/index.json")
    pages = data.get("wiki_pages")
    if not isinstance(pages, list):
        return None

    for page in pages:
        if not isinstance(page, dict) or _is_deleted_wiki_page(page):
            continue
        candidate = str(page.get("title") or "").strip()
        if candidate and candidate.casefold() == wanted:
            return candidate
    return None


# ----------------------------
# MCP server (read-only tools)
# ----------------------------

mcp = FastMCP("redmine-wiki (read-only)")


@mcp.tool()
def list_wiki_pages(project: str) -> dict[str, Any]:
    """
    List all wiki pages in a project:
    GET /projects/:project/wiki/index.json
    """
    data = _get_json(f"/projects/{_enc(project)}/wiki/index.json")
    pages = data.get("wiki_pages")
    if isinstance(pages, list):
        filtered = [p for p in pages if not _is_deleted_wiki_page(p)]
        data["wiki_pages"] = filtered
        if isinstance(data.get("total_count"), int):
            data["total_count"] = len(filtered)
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
    params = {"include": "attachments"} if include_attachments else None
    resolved_title = title

    def _build_wiki_path(page_title: str) -> str:
        base = f"/projects/{_enc(project)}/wiki/{_enc(page_title)}"
        if version is not None:
            return f"{base}/{int(version)}.json"
        return f"{base}.json"

    try:
        data = _get_json(_build_wiki_path(title), params=params)
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code if exc.response is not None else None
        if status != 404:
            raise

        matched_title = _resolve_wiki_title_case_insensitive(project, title)
        if not matched_title or matched_title == title:
            raise

        resolved_title = matched_title
        data = _get_json(_build_wiki_path(resolved_title), params=params)

    page = data.get("wiki_page", data)

    text = page.get("text") or ""
    truncated = False
    if isinstance(text, str) and len(text) > max_chars:
        page["text"] = text[:max_chars]
        truncated = True

    page["_text_truncated"] = truncated
    canonical_title = str(page.get("title") or resolved_title)
    page["_source"] = f"{REDMINE_BASE_URL}/projects/{project}/wiki/{canonical_title}"
    return page


@mcp.tool()
def get_attachment_meta(attachment_id: int) -> dict[str, Any]:
    """
    GET /attachments/:id.json
    The response includes content_url for downloading the actual file.
    """
    return _get_json(f"/attachments/{int(attachment_id)}.json")


@mcp.tool()
def get_issue(
    issue_id: int,
    include_journals: bool = True,
    include_attachments: bool = True,
    max_description_chars: int = 20000,
    max_journal_chars: int = 4000,
    max_journals: int = 50,
) -> dict[str, Any]:
    """
    Fetch a Redmine issue by global numeric issue ID (for example 12345):
      GET /issues/:id.json

    Example input JSON:
      {"issue_id": 12345, "include_journals": true, "include_attachments": true}

    Attachments include downloadable content_url values; images is a filtered image/* subset.
    """
    issue_id = _to_int(issue_id)
    max_description_chars = max(0, min(_to_int(max_description_chars, 20000), 100000))
    max_journal_chars = max(0, min(_to_int(max_journal_chars, 4000), 20000))
    max_journals = max(0, min(_to_int(max_journals, 50), 200))

    include_parts: list[str] = []
    if include_attachments:
        include_parts.append("attachments")
    if include_journals:
        include_parts.append("journals")
    params = {"include": ",".join(include_parts)} if include_parts else None

    try:
        data = _get_json(f"/issues/{issue_id}.json", params=params)
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code if exc.response is not None else None
        if status == 404:
            raise RuntimeError("Issue not found or not visible") from exc
        if status in {401, 403}:
            raise RuntimeError("Unauthorized/forbidden - check API key, basic auth, or permissions") from exc
        raise

    issue = data.get("issue", data)
    if not isinstance(issue, dict):
        raise RuntimeError("Unexpected Redmine response for issue lookup")

    resolved_id = _to_int(issue.get("id"), issue_id)
    description, description_truncated = _truncate(issue.get("description"), max_description_chars)
    result: dict[str, Any] = {
        "id": resolved_id,
        "subject": str(issue.get("subject") or ""),
        "description": description,
        "_description_truncated": description_truncated,
        "created_on": str(issue.get("created_on") or ""),
        "updated_on": str(issue.get("updated_on") or ""),
        "_source": f"{REDMINE_BASE_URL}/issues/{resolved_id}",
    }

    for key in ("project", "tracker", "status", "priority", "author", "assigned_to"):
        ref = _compact_named_ref(issue.get(key))
        if ref is not None:
            result[key] = ref

    if include_attachments:
        attachments: list[dict[str, Any]] = []
        images: list[dict[str, Any]] = []
        raw_attachments = issue.get("attachments")
        if isinstance(raw_attachments, list):
            for att in raw_attachments:
                if not isinstance(att, dict):
                    continue
                item: dict[str, Any] = {
                    "id": _to_int(att.get("id")),
                    "filename": str(att.get("filename") or ""),
                    "content_type": str(att.get("content_type") or ""),
                    "filesize": _to_int(att.get("filesize")),
                    "content_url": str(att.get("content_url") or ""),
                    "description": str(att.get("description") or ""),
                    "created_on": str(att.get("created_on") or ""),
                }
                author = _compact_named_ref(att.get("author"))
                if author is not None:
                    item["author"] = author
                attachments.append(item)
                if item["content_type"].lower().startswith("image/"):
                    images.append(item)
        result["attachments"] = attachments
        result["images"] = images

    if include_journals:
        journals: list[dict[str, Any]] = []
        raw_journals = issue.get("journals")
        if isinstance(raw_journals, list):
            ordered = sorted(
                [j for j in raw_journals if isinstance(j, dict)],
                key=lambda j: str(j.get("created_on") or ""),
                reverse=True,
            )
            for journal in ordered[:max_journals]:
                notes, notes_truncated = _truncate(journal.get("notes"), max_journal_chars)
                journal_item: dict[str, Any] = {
                    "id": _to_int(journal.get("id")),
                    "created_on": str(journal.get("created_on") or ""),
                    "notes": notes,
                    "_notes_truncated": notes_truncated,
                    "details": journal.get("details", []),
                }
                user = _compact_named_ref(journal.get("user"))
                if user is not None:
                    journal_item["user"] = user
                journals.append(journal_item)
        result["journals"] = journals

    return result


def _safe_project_to_path(project: str) -> Path:
    # allow only simple names to avoid path traversal
    if not re.fullmatch(r"[A-Za-z0-9_-]+", project):
        raise ValueError("Invalid project name.")
    p = (INDEX_DIR / f"{project}.md").resolve()
    if not str(p).startswith(str(INDEX_DIR)):
        raise ValueError("Invalid path.")
    if not p.exists():
        raise FileNotFoundError(f"No index file found for project '{project}' at {p}")
    return p


def _read_index(project: str) -> str:
    p = _safe_project_to_path(project)
    return p.read_text(encoding="utf-8")


def _split_sections(md: str) -> list[tuple[str, str]]:
    """
    Split by H2 headings: lines starting with '## '.
    Returns [(section_title, section_body_markdown), ...]
    """
    lines = md.splitlines()
    sections: list[tuple[str, list[str]]] = []
    current_title = "ROOT"
    current_body: list[str] = []

    for line in lines:
        if line.startswith("## "):
            # flush previous
            sections.append((current_title, current_body))
            current_title = line[3:].strip()
            current_body = []
        else:
            current_body.append(line)

    sections.append((current_title, current_body))
    # convert bodies to strings
    return [(t, "\n".join(b).strip()) for (t, b) in sections if t]


@mcp.tool()
def list_index_sections(project: str) -> dict[str, Any]:
    """
    Lists available section headings in indices/<project>.md.
    """
    md = _read_index(project)
    sections = _split_sections(md)
    titles = [t for (t, _body) in sections if t != "ROOT"]
    return {"project": project, "sections": titles, "count": len(titles)}


@mcp.tool()
def get_index_section(project: str, section: str, max_chars: int = 12000) -> dict[str, Any]:
    """
    Returns a single section's markdown (bounded) from indices/<project>.md.
    """
    md = _read_index(project)
    sections = _split_sections(md)

    # exact match first; fallback: case-insensitive
    body = None
    for t, b in sections:
        if t == section:
            body = b
            break
    if body is None:
        for t, b in sections:
            if t.lower() == section.lower():
                body = b
                section = t
                break

    if body is None:
        return {"project": project, "section": section, "found": False}

    truncated = False
    if len(body) > max_chars:
        body = body[:max_chars]
        truncated = True

    return {"project": project, "section": section, "found": True, "truncated": truncated, "markdown": body}


@mcp.tool()
def get_index_chunk(project: str, offset: int = 0, max_chars: int = 12000) -> dict[str, Any]:
    """
    Returns a raw markdown slice from indices/<project>.md (bounded).
    Useful when you don't know which section to fetch.
    """
    md = _read_index(project)
    offset = max(0, int(offset))
    max_chars = max(500, min(int(max_chars), 30000))

    chunk = md[offset: offset + max_chars]
    return {
        "project": project,
        "offset": offset,
        "max_chars": max_chars,
        "returned_chars": len(chunk),
        "has_more": (offset + max_chars) < len(md),
        "markdown": chunk,
    }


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
