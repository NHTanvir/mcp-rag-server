"""Command line: ``mcp-rag-server serve|search``."""

from __future__ import annotations

import argparse
import sys

from .index import DocIndex
from .server import build_server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mcp-rag-server", description="MCP RAG server: local document search for MCP clients."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve", help="index a folder and serve it over MCP (stdio)")
    serve.add_argument("--root", default=".", help="folder to index (default: current directory)")
    serve.add_argument("--exclude", action="append", default=[], help='glob or folder to skip, e.g. "*.lock" or "drafts/"')
    search = sub.add_parser("search", help="search from the terminal to check what the server sees")
    search.add_argument("query")
    search.add_argument("--root", default=".")
    search.add_argument("--exclude", action="append", default=[], help="glob or folder to skip (repeatable)")
    search.add_argument("-k", type=int, default=5)
    args = parser.parse_args(argv)

    index = DocIndex(args.root, exclude=args.exclude)
    chunks = index.build()
    if args.command == "serve":
        # stdout carries the MCP protocol, so status goes to stderr.
        print(f"mcp-rag-server: {chunks} chunks indexed under {index.root}", file=sys.stderr)
        build_server(index).run("stdio")
        return 0
    for chunk, score in index.search(args.query, args.k):
        first = next((line.strip() for line in chunk.text.splitlines() if line.strip()), "")
        print(f"{chunk.path}:{chunk.start_line}-{chunk.end_line}  ({score:.3f})  {first[:100]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
