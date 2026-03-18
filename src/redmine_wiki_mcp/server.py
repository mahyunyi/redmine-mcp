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


def _clean_env_value(value: str) -> str:
    """
    Docker --env-file keeps quotes as literal characters, unlike shell source.
    Normalize both styles by stripping one matching wrapping quote pair.
    """
    text = value.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {'"', "'"}:
        return text[1:-1]
    return text


def _env_int(name: str, default: int) -> int:
    raw = _clean_env_value(os.getenv(name, "")).strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


DEFAULT_HOST = os.getenv("MCP_HOST", "127.0.0.1")
DEFAULT_PORT = _env_int("MCP_PORT", 6767)
DEFAULT_PATH = os.getenv("MCP_PATH", "/mcp")


def _env_truthy(value: str) -> bool:
    return _clean_env_value(value).lower() not in {"0", "false", "no"}


def _allowed_origins_from_env() -> set[str]:
    # Comma-separated origins; example:
    # ALLOWED_ORIGINS="https://claude.company.com,http://localhost:1234"
    raw = _clean_env_value(os.getenv("ALLOWED_ORIGINS", ""))
    return {_clean_env_value(origin).strip() for origin in raw.split(",") if _clean_env_value(origin).strip()}


def _default_index_dir() -> Path:
    """
    Resolve a practical default index directory.
    - Respect explicit INDEX_DIR if set.
    - Prefer current working directory's ./indices (works in docker WORKDIR=/app and local repo root).
    - Fallback to legacy path relative to this module for backward compatibility.
    """
    configured = _clean_env_value(os.getenv("INDEX_DIR", ""))
    if configured:
        return Path(configured).expanduser().resolve()

    cwd_indices = (Path.cwd() / "indices").resolve()
    if cwd_indices.exists():
        return cwd_indices

    legacy = (Path(__file__).resolve().parent.parent.parent / "indices").resolve()
    return legacy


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


@dataclass(frozen=True)
class RuntimeConfig:
    base_url: str
    api_key: str
    verify_ssl: bool
    basic_user: str
    basic_pass: str
    index_dir: Path
    allowed_origins: set[str]


_runtime_config: RuntimeConfig | None = None
_http: httpx.Client | None = None
redmine: RedmineClient | None = None


def _load_runtime_config() -> RuntimeConfig:
    base_url = _clean_env_value(os.environ.get("REDMINE_BASE_URL", "")).rstrip("/")
    api_key = _clean_env_value(os.environ.get("REDMINE_API_KEY", ""))
    verify_ssl = _env_truthy(os.getenv("REDMINE_VERIFY_SSL", "1"))
    basic_user = _clean_env_value(os.getenv("REDMINE_BASIC_USER", ""))
    basic_pass = _clean_env_value(os.getenv("REDMINE_BASIC_PASS", ""))

    missing: list[str] = []
    if not base_url:
        missing.append("REDMINE_BASE_URL")
    if not api_key:
        missing.append("REDMINE_API_KEY")
    if missing:
        vars_text = ", ".join(missing)
        raise RuntimeError(
            f"Missing required environment variable(s): {vars_text}. "
            "Create .env from .env.example and set required values."
        )
    if not re.match(r"^https?://", base_url):
        raise RuntimeError(
            "REDMINE_BASE_URL must start with http:// or https:// "
            f"(current value: {base_url!r})"
        )

    return RuntimeConfig(
        base_url=base_url,
        api_key=api_key,
        verify_ssl=verify_ssl,
        basic_user=basic_user,
        basic_pass=basic_pass,
        index_dir=_default_index_dir(),
        allowed_origins=_allowed_origins_from_env(),
    )


def _close_http_client() -> None:
    global _http
    if _http is not None:
        _http.close()
        _http = None


def configure_runtime_from_env() -> RuntimeConfig:
    global _runtime_config, _http, redmine

    config = _load_runtime_config()
    _close_http_client()
    _http = httpx.Client(
        base_url=config.base_url,
        headers={"X-Redmine-API-Key": config.api_key},
        auth=(config.basic_user, config.basic_pass) if config.basic_user and config.basic_pass else None,
        timeout=30.0,
        verify=config.verify_ssl,
    )
    redmine = RedmineClient(
        base_url=config.base_url,
        api_key=config.api_key,
        verify_ssl=config.verify_ssl,
    )
    _runtime_config = config
    return config


def _require_runtime_config() -> RuntimeConfig:
    if _runtime_config is None:
        raise RuntimeError(
            "Runtime is not configured. Start via 'redmine-wiki-mcp serve stdio' or "
            "'redmine-wiki-mcp serve http'."
        )
    return _runtime_config


def _require_http_client() -> httpx.Client:
    client = _http
    if client is None:
        raise RuntimeError(
            "Redmine HTTP client is not initialized. Start the server via the CLI so env config is loaded."
        )
    return client


def _get_json(path: str, params: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    client = _require_http_client()
    r = client.get(path, params=params)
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


def _build_issue_commit_name(issue_id: int, subject: str) -> str:
    return f"Issue {int(issue_id)} - {subject}"


def _build_issue_branch_tracker_segment(tracker_name: str) -> str:
    words = str(tracker_name).split(" ")
    normalized_words = [word.strip().lower().replace("technical", "tech") for word in words]
    return "".join(normalized_words)


def _build_issue_branch_subject_segment(subject: str) -> str:
    slug = str(subject).strip().lower()
    slug = re.sub(r"[ ]+", "-", slug)
    slug = re.sub(r"[^-a-z0-9]", "", slug)
    slug = re.sub(r"-+", "-", slug)
    slug = re.sub(r"^-+", "", slug)
    return slug


def _build_issue_branch_name(tracker_name: str, issue_id: int, subject: str) -> str:
    tracker_segment = _build_issue_branch_tracker_segment(tracker_name)
    id_segment = str(int(issue_id))
    subject_segment = _build_issue_branch_subject_segment(subject)
    return "/".join([tracker_segment, id_segment, subject_segment])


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
    base_url = _require_runtime_config().base_url
    page["_source"] = f"{base_url}/projects/{project}/wiki/{canonical_title}"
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
    tracker_ref = _compact_named_ref(issue.get("tracker"))
    tracker_name = str(tracker_ref.get("name") or "") if tracker_ref is not None else ""
    subject = str(issue.get("subject") or "").strip()
    description, description_truncated = _truncate(issue.get("description"), max_description_chars)
    result: dict[str, Any] = {
        "id": resolved_id,
        "subject": subject,
        "commit_name": _build_issue_commit_name(resolved_id, subject),
        "branch_name": _build_issue_branch_name(tracker_name, resolved_id, subject),
        "description": description,
        "_description_truncated": description_truncated,
        "created_on": str(issue.get("created_on") or ""),
        "updated_on": str(issue.get("updated_on") or ""),
        "_source": f"{_require_runtime_config().base_url}/issues/{resolved_id}",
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
    index_dir = _require_runtime_config().index_dir
    p = (index_dir / f"{project}.md").resolve()
    try:
        p.relative_to(index_dir)
    except ValueError as exc:
        raise ValueError("Invalid path.") from exc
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
    if origin in _require_runtime_config().allowed_origins:
        return True

    try:
        o = urlparse(origin)
    except Exception:
        return False

    host = (o.hostname or "").lower()
    return host in {"localhost", "127.0.0.1", "::1"}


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


def create_http_app(path: str = DEFAULT_PATH):
    http_app = mcp.http_app(path=path)
    http_app.add_middleware(OriginGuardMiddleware)
    http_app.add_route("/healthz", healthz, methods=["GET"])
    return http_app


app = create_http_app(path=DEFAULT_PATH)


def _log_startup(config: RuntimeConfig, transport: str, host: str | None = None, port: int | None = None, path: str | None = None) -> None:
    print(f"[redmine-wiki-mcp] transport={transport}")
    if host is not None and port is not None and path is not None:
        print(f"[redmine-wiki-mcp] endpoint=http://{host}:{port}{path}")
    print(f"[redmine-wiki-mcp] base_url={config.base_url} verify_ssl={config.verify_ssl}")
    print(f"[redmine-wiki-mcp] api_key_loaded={bool(config.api_key)}")
    print(f"[redmine-wiki-mcp] index_dir={config.index_dir}")


def serve_stdio() -> None:
    config = configure_runtime_from_env()
    _log_startup(config, transport="stdio")
    mcp.run(transport="stdio")


def serve_http(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, path: str = DEFAULT_PATH) -> None:
    config = configure_runtime_from_env()
    _log_startup(config, transport="http", host=host, port=port, path=path)
    http_app = create_http_app(path=path)
    import uvicorn
    uvicorn.run(http_app, host=host, port=port)


def run() -> None:
    # Backward-compatible alias. Default behavior is now stdio transport.
    serve_stdio()


__all__ = [
    "DEFAULT_HOST",
    "DEFAULT_PORT",
    "DEFAULT_PATH",
    "app",
    "configure_runtime_from_env",
    "create_http_app",
    "run",
    "serve_http",
    "serve_stdio",
]
