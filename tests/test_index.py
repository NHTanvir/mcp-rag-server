import pytest

from mcp_rag_server.index import DocIndex, chunk_lines, tokenize


@pytest.fixture
def docs(tmp_path):
    (tmp_path / "guide.md").write_text("# Deploy\nRun make deploy to ship.\n\n# Rollback\nUse make rollback.\n")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "auth.py").write_text("def refresh_token(user):\n    return issue_jwt(user)\n")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "junk.js").write_text("refresh_token refresh_token")
    return tmp_path


def test_tokenize_splits_snake_case():
    assert tokenize("refresh_token()") == ["refresh_token", "refresh", "token"]


def test_chunk_lines_overlap_and_numbers():
    chunks = chunk_lines("a.txt", "\n".join(f"line {i}" for i in range(1, 101)), size=40, overlap=10)
    assert [(c.start_line, c.end_line) for c in chunks] == [(1, 40), (31, 70), (61, 100)]


def test_search_skips_vendor_dirs_and_ranks(docs):
    index = DocIndex(docs)
    assert index.build() == 2
    chunk, score = index.search("refresh token", k=1)[0]
    assert chunk.path == "src/auth.py" and chunk.start_line == 1 and score > 0
    assert index.search("rollback")[0][0].path == "guide.md"


def test_read_line_range_and_traversal_guard(docs):
    index = DocIndex(docs)
    assert index.read("guide.md", 4, 5) == "# Rollback\nUse make rollback."
    with pytest.raises(ValueError):
        index.read("../outside.txt")
