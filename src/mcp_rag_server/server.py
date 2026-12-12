"""MCP server exposing the document index as tools for Claude Code, Claude Desktop and Cursor."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from .index import DocIndex

INSTRUCTIONS = (
    "Search the user's local documents and code. Call search_documents first, then read_document "
    "with a returned path and line range for more context. Cite results as path:start-end."
)


def build_server(index: DocIndex) -> MCPServer:
    """Create the MCP server with search, read, list and reindex tools bound to ``index``."""
    server = MCPServer("mcp-rag-server", instructions=INSTRUCTIONS)

    @server.tool()
    def search_documents(query: str, k: int = 5, path_glob: str | None = None) -> list[dict]:
        """Keyword (BM25) search; optional path_glob such as "docs/*" or "*.py" limits which files match."""
        return [
            {
                "path": chunk.path,
                "start_line": chunk.start_line,
                "end_line": chunk.end_line,
                "score": round(score, 4),
                "text": chunk.text,
            }
            for chunk, score in index.search(query, max(1, min(k, 50)), path_glob)
        ]

    @server.tool()
    def read_document(path: str, start_line: int | None = None, end_line: int | None = None) -> str:
        """Read a file from the indexed folder, optionally only lines start_line..end_line (1-based)."""
        return index.read(path, start_line, end_line)

    @server.tool()
    def list_documents() -> list[str]:
        """Relative paths of every indexed file."""
        return sorted({chunk.path for chunk in index.chunks})

    @server.tool()
    def reindex() -> str:
        """Rebuild the index after files were added, changed or deleted."""
        chunks = index.build()
        return f"indexed {chunks} chunks from {len({c.path for c in index.chunks})} files"

    return server
