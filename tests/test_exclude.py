from mcp_rag_server import DocIndex
from mcp_rag_server.cli import main


def make_tree(tmp_path):
    (tmp_path / "drafts").mkdir()
    (tmp_path / "drafts" / "plan.md").write_text("Launch plan draft.\n")
    (tmp_path / "plan.md").write_text("Final launch plan.\n")
    (tmp_path / "deps.lock").write_text("launch==1.0\n")
    (tmp_path / "deps.json").write_text('{"launch": "1.0"}\n')
    return tmp_path


def test_exclude_globs_and_folders(tmp_path):
    root = make_tree(tmp_path)
    assert len(DocIndex(root).files()) == 3
    index = DocIndex(root, exclude=["drafts/", "*.json"])
    assert [p.relative_to(root).as_posix() for p in index.files()] == ["plan.md"]


def test_cli_exclude_flag(tmp_path, capsys):
    root = make_tree(tmp_path)
    assert main(["search", "launch plan", "--root", str(root), "--exclude", "drafts/"]) == 0
    out = capsys.readouterr().out
    assert "plan.md:1-1" in out and "drafts/" not in out
