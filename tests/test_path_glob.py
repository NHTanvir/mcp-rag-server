import asyncio

from mcp_rag_server import DocIndex, build_server


def make_index(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "cache.md").write_text("The cache expires after ten minutes.\n")
    (tmp_path / "cache.py").write_text("CACHE_TTL = 600  # cache expiry in seconds\n")
    index = DocIndex(tmp_path)
    index.build()
    return index


def test_search_glob_limits_paths(tmp_path):
    index = make_index(tmp_path)
    assert {c.path for c, _ in index.search("cache")} == {"docs/cache.md", "cache.py"}
    assert [c.path for c, _ in index.search("cache", path_glob="*.py")] == ["cache.py"]
    assert [c.path for c, _ in index.search("cache", path_glob="docs/*")] == ["docs/cache.md"]


def test_search_tool_accepts_path_glob(tmp_path):
    server = build_server(make_index(tmp_path))
    result = asyncio.run(server.call_tool("search_documents", {"query": "cache", "path_glob": "docs/*"}))
    assert [hit["path"] for hit in result.structured_content["result"]] == ["docs/cache.md"]
