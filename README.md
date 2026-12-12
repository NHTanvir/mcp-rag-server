# mcp-rag-server — MCP RAG Server for Claude Code, Claude Desktop and Cursor

[![CI](https://github.com/NHTanvir/mcp-rag-server/actions/workflows/ci.yml/badge.svg)](https://github.com/NHTanvir/mcp-rag-server/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

**mcp-rag-server** is a Model Context Protocol (MCP) server that adds retrieval-augmented generation (RAG) to any MCP client: it indexes a local folder of docs and code with BM25 and gives Claude Code, Claude Desktop, Cursor and other agents tools to search it and read exact line ranges. It runs locally over stdio — no vector database, no embeddings, no API key, and your files never leave your machine.

## What is an MCP RAG server?

[MCP](https://modelcontextprotocol.io) is the open protocol AI apps use to call external tools. An MCP RAG server is a tool provider for retrieval: instead of pasting files into a chat, the assistant searches your knowledge base on demand, reads only the relevant lines, and cites them as `path:start-end`.

## How does it work?

1. **Walk** the folder (skipping `.git`, `node_modules`, virtualenvs, build output and files over 1 MB).
2. **Chunk** every text or code file into overlapping 40-line windows that keep line numbers.
3. **Index** the chunks with BM25 (file paths and `snake_case` parts are searchable too).
4. **Serve** four MCP tools over stdio; the client decides when to call them.

```mermaid
flowchart LR
    F[Local folder] --> C[40-line chunks<br/>with line numbers]
    C --> B[BM25 index]
    A[Claude Code / Claude Desktop / Cursor] -- search_documents --> B
    A -- read_document --> F
```

| Tool | What it returns |
|---|---|
| `search_documents(query, k=5)` | best chunks with `path`, `start_line`, `end_line`, `score`, `text` |
| `read_document(path, start_line?, end_line?)` | file text or an exact line range (paths outside the root are refused) |
| `list_documents()` | every indexed file |
| `reindex()` | rebuilds the index after files change |

## Quickstart

```bash
pip install git+https://github.com/NHTanvir/mcp-rag-server
mcp-rag-server search "how do we deploy" --root ~/notes   # check what the server will see
```

**Claude Code**

```bash
claude mcp add docs -- mcp-rag-server serve --root /absolute/path/to/docs
```

**Claude Desktop** (`claude_desktop_config.json`) and **Cursor** (`.cursor/mcp.json`)

```json
{
  "mcpServers": {
    "docs": {
      "command": "mcp-rag-server",
      "args": ["serve", "--root", "/absolute/path/to/docs"]
    }
  }
}
```

No install needed with [uv](https://docs.astral.sh/uv/): use `"command": "uvx"` and `"args": ["--from", "git+https://github.com/NHTanvir/mcp-rag-server", "mcp-rag-server", "serve", "--root", "/absolute/path/to/docs"]`.

Then ask your assistant things like *"Search my docs for the rollback procedure and summarize it with citations."* Check your client's MCP documentation if its config location differs.

## MCP RAG server vs. other options

| | Paste files into chat | Vector-DB RAG server | mcp-rag-server |
|---|---|---|---|
| Setup | none | embedding model + vector store | `pip install` + one config line |
| Exact names, error codes, identifiers | manual | often missed | strong (BM25) |
| Citations | manual | chunk ids | `path:start-end` line ranges |
| Privacy | files go to the chat | depends on embedder | fully local |
| Paraphrase / semantic matching | n/a | strong | keyword-based |

## FAQ

**Which MCP clients does it work with?** Any client that supports stdio MCP servers — Claude Code, Claude Desktop, Cursor, Windsurf, VS Code agents and others.

**Does it send my files anywhere?** No. Indexing and search run locally; only the snippets your assistant chooses to read go into its context.

**What files are indexed?** Markdown, text, reStructuredText and common source/config formats (`.py`, `.ts`, `.go`, `.rs`, `.java`, `.yaml`, `.json`, …) up to 1 MB each. PDFs are indexed too when you install the extra: `pip install "mcp-rag-server[pdf] @ git+https://github.com/NHTanvir/mcp-rag-server"` — extracted text is prefixed with `[page n]` markers so citations point at pages.

**How do I refresh the index?** Ask the assistant to call `reindex`, or restart the server.

**Why BM25 instead of embeddings?** It needs no model download or API key, is instant to build, and is excellent for the exact terms people search docs and code for.

## Limitations

- Keyword search: it finds words that appear in the files, not paraphrases.
- The index lives in memory and is rebuilt at start-up.
- Scanned PDFs without a text layer are not OCR'd.

## Contributing

Issues and pull requests are welcome. Run `pip install -e ".[dev]" && pytest` before opening a PR.

## License

MIT — see [LICENSE](LICENSE).

## Citation

Use GitHub's "Cite this repository" button (see [CITATION.cff](CITATION.cff)).
