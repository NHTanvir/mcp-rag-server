import asyncio

import pytest

from mcp_rag_server import DocIndex, build_server
from mcp_rag_server.cli import main


@pytest.fixture
def server(tmp_path):
    (tmp_path / "guide.md").write_text("# Deploy\nRun make deploy.\n\n# Rollback\nUse make rollback.\n")
    (tmp_path / "notes.txt").write_text("Weekly sync is on Tuesday.\n")
    index = DocIndex(tmp_path)
    index.build()
    return build_server(index)


def call(server, name, arguments):
    return asyncio.run(server.call_tool(name, arguments))


def test_tools_are_registered(server):
    names = {tool.name for tool in asyncio.run(server.list_tools())}
    assert names == {"search_documents", "read_document", "list_documents", "reindex"}


def test_search_and_read_tools(server):
    hits = call(server, "search_documents", {"query": "rollback", "k": 1}).structured_content["result"]
    assert hits[0]["path"] == "guide.md" and hits[0]["start_line"] == 1
    text = call(server, "read_document", {"path": "guide.md", "start_line": 4, "end_line": 5})
    assert text.structured_content["result"] == "# Rollback\nUse make rollback."
    listed = call(server, "list_documents", {}).structured_content["result"]
    assert listed == ["guide.md", "notes.txt"]


def test_read_tool_refuses_paths_outside_root(server):
    try:
        result = call(server, "read_document", {"path": "../secret.txt"})
    except Exception:
        return
    assert result.is_error


def test_cli_search(tmp_path, capsys):
    (tmp_path / "faq.md").write_text("Passwords reset from the account page.\n")
    assert main(["search", "reset password", "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out.startswith("faq.md:1-1")
