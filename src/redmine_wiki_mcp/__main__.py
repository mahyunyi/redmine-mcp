from __future__ import annotations

import argparse
from typing import Sequence

from redmine_wiki_mcp.server import (
    DEFAULT_HOST,
    DEFAULT_PATH,
    DEFAULT_PORT,
    serve_http,
    serve_stdio,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="redmine-wiki-mcp",
        description="Run the Redmine Wiki MCP server.",
    )

    sub = parser.add_subparsers(dest="command")
    serve = sub.add_parser("serve", help="Serve MCP over stdio or HTTP.")
    transport_sub = serve.add_subparsers(dest="transport")

    transport_sub.add_parser("stdio", help="Run stdio transport (default).")

    http_parser = transport_sub.add_parser("http", help="Run streamable HTTP transport.")
    http_parser.add_argument("--host", default=DEFAULT_HOST, help=f"Bind host (default: {DEFAULT_HOST}).")
    http_parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"Bind port (default: {DEFAULT_PORT}).")
    http_parser.add_argument("--path", default=DEFAULT_PATH, help=f"MCP path (default: {DEFAULT_PATH}).")

    return parser


def main(argv: Sequence[str] | None = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        if args.command is None:
            serve_stdio()
            return

        if args.command == "serve":
            if args.transport in {None, "stdio"}:
                serve_stdio()
                return
            if args.transport == "http":
                serve_http(host=args.host, port=args.port, path=args.path)
                return
    except RuntimeError as exc:
        parser.exit(status=1, message=f"error: {exc}\n")

    parser.error("Unknown command")


if __name__ == "__main__":
    main()
