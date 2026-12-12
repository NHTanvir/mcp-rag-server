"""Line-aware chunking and a BM25 index over a local folder of documents and code."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path

DEFAULT_SUFFIXES = frozenset(
    ".md .markdown .mdx .txt .rst .adoc .py .js .ts .tsx .jsx .go .rs .java .kt .rb .php .c .h .cpp "
    ".cs .swift .sh .sql .toml .yaml .yml .json .html .css".split()
)
SKIP_DIRS = frozenset({".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"})
_TOKEN = re.compile(r"[a-z0-9_]+")


def tokenize(text: str) -> list[str]:
    """Lowercase word tokens; snake_case identifiers also yield their parts."""
    tokens = []
    for token in _TOKEN.findall(text.lower()):
        tokens.append(token)
        if "_" in token:
            tokens += [part for part in token.split("_") if part]
    return tokens


@dataclass
class Chunk:
    path: str
    start_line: int
    end_line: int
    text: str


def chunk_lines(path: str, text: str, size: int = 40, overlap: int = 10) -> list[Chunk]:
    """Windows of ``size`` lines that overlap by ``overlap`` lines, keeping 1-based line numbers."""
    lines = text.splitlines()
    chunks, start, step = [], 0, max(size - overlap, 1)
    while start < len(lines):
        window = lines[start : start + size]
        if any(line.strip() for line in window):
            chunks.append(Chunk(path, start + 1, start + len(window), "\n".join(window)))
        if start + size >= len(lines):
            break
        start += step
    return chunks


class DocIndex:
    """BM25 search over every text file under ``root``; paths are stored relative to it."""

    def __init__(
        self,
        root: str | Path,
        suffixes=DEFAULT_SUFFIXES,
        max_bytes: int = 1_000_000,
        exclude: list[str] | None = None,
    ) -> None:
        self.root = Path(root).expanduser().resolve()
        self.suffixes = suffixes
        self.exclude = list(exclude or [])
        self.max_bytes = max_bytes
        self.chunks: list[Chunk] = []
        self._postings: dict[str, list[tuple[int, int]]] = {}
        self._lengths: list[int] = []

    def files(self) -> list[Path]:
        found = []
        for path in sorted(self.root.rglob("*")):
            relative = path.relative_to(self.root)
            if any(p in SKIP_DIRS or p.startswith(".") for p in relative.parts[:-1]):
                continue
            if self._excluded(relative.as_posix()):
                continue
            if path.is_file() and path.suffix.lower() in self.suffixes and path.stat().st_size <= self.max_bytes:
                found.append(path)
        return found

    def _excluded(self, relative: str) -> bool:
        """True for paths matching an exclude glob (``*.lock``) or under an excluded folder (``drafts/``)."""
        return any(
            relative.startswith(pattern) if pattern.endswith("/") else fnmatch(relative, pattern)
            for pattern in self.exclude
        )

    def build(self) -> int:
        """(Re)index every file; returns the number of chunks."""
        self.chunks = []
        for path in self.files():
            text = path.read_text(encoding="utf-8", errors="replace")
            self.chunks += chunk_lines(path.relative_to(self.root).as_posix(), text)
        postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        self._lengths = []
        for i, chunk in enumerate(self.chunks):
            counts = Counter(tokenize(f"{chunk.path}\n{chunk.text}"))
            for term, tf in counts.items():
                postings[term].append((i, tf))
            self._lengths.append(sum(counts.values()))
        self._postings = dict(postings)
        return len(self.chunks)

    def search(self, query: str, k: int = 5, k1: float = 1.5, b: float = 0.75) -> list[tuple[Chunk, float]]:
        """Top ``k`` chunks for ``query`` by BM25."""
        n = len(self._lengths)
        if not n:
            return []
        avgdl = sum(self._lengths) / n or 1.0
        scores: dict[int, float] = defaultdict(float)
        for term in set(tokenize(query)):
            postings = self._postings.get(term, [])
            idf = math.log(1 + (n - len(postings) + 0.5) / (len(postings) + 0.5))
            for i, tf in postings:
                scores[i] += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * self._lengths[i] / avgdl))
        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:k]
        return [(self.chunks[i], score) for i, score in ranked]

    def resolve(self, path: str) -> Path:
        """Absolute path inside ``root``; raises ``ValueError`` for anything outside it."""
        target = (self.root / path).resolve()
        if target != self.root and self.root not in target.parents:
            raise ValueError(f"{path!r} is outside the indexed folder")
        return target

    def read(self, path: str, start_line: int | None = None, end_line: int | None = None) -> str:
        """File text, optionally limited to an inclusive 1-based line range."""
        lines = self.resolve(path).read_text(encoding="utf-8", errors="replace").splitlines()
        start = max(start_line or 1, 1)
        end = min(end_line or len(lines), len(lines))
        return "\n".join(lines[start - 1 : end])
