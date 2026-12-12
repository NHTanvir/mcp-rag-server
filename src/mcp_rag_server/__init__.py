"""MCP RAG server: local BM25 document search exposed over the Model Context Protocol."""

from .index import Chunk, DocIndex, chunk_lines, tokenize
from .server import build_server

__version__ = "0.1.0"

__all__ = ["Chunk", "DocIndex", "build_server", "chunk_lines", "tokenize"]
