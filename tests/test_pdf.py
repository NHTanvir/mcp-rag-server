import sys
import types

from mcp_rag_server import DocIndex


class Page:
    def __init__(self, text):
        self.text = text

    def extract_text(self):
        return self.text


class FakeReader:
    def __init__(self, path):
        self.pages = [Page("Quarterly report"), Page("Revenue grew 8 percent in Q3.")]


def test_pdf_pages_are_indexed_and_readable(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "pypdf", types.SimpleNamespace(PdfReader=FakeReader))
    (tmp_path / "report.pdf").write_bytes(b"%PDF-1.4 stub")
    index = DocIndex(tmp_path)
    assert index.build() == 1
    chunk, _ = index.search("revenue Q3")[0]
    assert chunk.path == "report.pdf"
    assert index.read("report.pdf", 3, 4) == "[page 2]\nRevenue grew 8 percent in Q3."


def test_pdf_skipped_without_pypdf(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "pypdf", None)
    (tmp_path / "report.pdf").write_bytes(b"%PDF-1.4 stub")
    assert DocIndex(tmp_path).build() == 0
