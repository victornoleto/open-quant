"""PDF extraction: page markers, engine fallback, metadata and skipping an unchanged PDF."""
import json

import pytest

from oq_brain import extract


def _pdf(tmp_path, data=b"%PDF-1.7 fake"):
    pdf = tmp_path / "raw" / "some-book-2020.pdf"
    pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf.write_bytes(data)
    return pdf


def test_join_pages_writes_a_marker_before_each_page():
    assert extract.join_pages([(1, "Title\n"), (2, ""), (3, "Body")]) == "[PAGE 1]\nTitle\n\n[PAGE 2]\n\n[PAGE 3]\nBody\n"


def test_extract_writes_content_and_meta_with_the_first_engine_that_works(tmp_path):
    def broken(pdf):
        raise RuntimeError("layout model crashed")

    def missing(pdf):
        raise ImportError("No module named 'docling'")

    out = tmp_path / "extracted" / "some-book-2020"
    meta = extract.extract(_pdf(tmp_path), out, engines=[("docling", missing), ("other", broken),
                                                          ("pymupdf", lambda pdf: [(1, "a"), (2, "b")])])
    assert (out / "content.md").read_text() == "[PAGE 1]\na\n\n[PAGE 2]\nb\n"
    assert meta == json.loads((out / "meta.json").read_text())
    assert meta["engine"] == "pymupdf" and meta["pages"] == 2 and meta["source"] == "some-book-2020.pdf"
    assert meta["fallbacks"] == ["docling: No module named 'docling'", "other: layout model crashed"]
    assert len(meta["sha256"]) == 64 and meta["chars"] == len((out / "content.md").read_text())


def test_extract_fails_with_every_engine_reason(tmp_path):
    def broken(pdf):
        raise RuntimeError("bad xref")
    with pytest.raises(extract.ExtractError, match="bad xref.*install oq-brain\\[extract\\]"):
        extract.extract(_pdf(tmp_path), tmp_path / "out", engines=[("pymupdf", broken)])
    assert not (tmp_path / "out" / "content.md").exists()


def test_extract_refuses_a_pdf_without_text(tmp_path):
    with pytest.raises(extract.ExtractError, match="no text"):
        extract.extract(_pdf(tmp_path), tmp_path / "out", engines=[("pymupdf", lambda pdf: [(1, "  ")])])


def test_is_current_compares_the_pdf_hash_with_meta(tmp_path):
    pdf = _pdf(tmp_path)
    out = tmp_path / "out"
    assert not extract.is_current(pdf, out)
    extract.extract(pdf, out, engines=[("pymupdf", lambda p: [(1, "x")])])
    assert extract.is_current(pdf, out)
    pdf.write_bytes(b"%PDF-1.7 changed")
    assert not extract.is_current(pdf, out)
