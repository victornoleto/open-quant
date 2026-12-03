"""`oq-brain check-quotes`: default file set, exit code and printed violations."""
from oq_brain import cli


def _write(root, rel, body):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)
    return path


def test_check_quotes_without_summaries_passes(tmp_path, capsys):
    assert cli.main(["check-quotes", "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out == ""


def test_check_quotes_scans_summaries_and_dossiers_by_default(tmp_path, capsys):
    _write(tmp_path, "brain/sources/books/summary/book-a-2020.md", '"one two three four" unlocated\n')
    _write(tmp_path, "brain/sources/books/dossier/topic.md", '"five six seven eight" p. 2\n')
    _write(tmp_path, "brain/sources/books/catalog.md", '"nine ten eleven twelve" unlocated\n')
    assert cli.main(["check-quotes", "--root", str(tmp_path)]) == 1
    out = capsys.readouterr().out.splitlines()
    assert out == ["brain/sources/books/summary/book-a-2020.md: line 1: quote without a locator "
                   "(p. n, t=n or frame fNNN)", "1 quote violation(s)"]


def test_check_quotes_on_explicit_paths(tmp_path, capsys):
    ok = _write(tmp_path, "notes/ok.md", '"one two three four" p. 9\n')
    assert cli.main(["check-quotes", "--root", str(tmp_path), str(ok)]) == 0


def test_extract_skips_unchanged_pdfs_and_reports_failures(tmp_path, capsys, monkeypatch):
    from oq_brain import extract

    raw = tmp_path / "brain/private/books/raw"
    _write(tmp_path, "brain/private/books/raw/a-book.pdf", "%PDF a")
    _write(tmp_path, "brain/private/books/raw/b-book.pdf", "%PDF b")

    def docling(pdf):
        if pdf.name.startswith("b"):
            raise RuntimeError("bad xref")
        return [(1, "text")]

    monkeypatch.setattr(extract, "ENGINES", [("docling", docling)])
    assert cli.main(["extract", "--root", str(tmp_path)]) == 1
    assert capsys.readouterr().out.splitlines() == [
        "a-book.pdf: 1 pages, 14 chars via docling",
        "FAILED b-book.pdf: docling: bad xref (install oq-brain[extract] for the engines)"]
    assert (tmp_path / "brain/private/books/extracted/a-book/content.md").exists()

    monkeypatch.setattr(extract, "ENGINES", [("docling", lambda pdf: 1 / 0), ("pymupdf", lambda pdf: [(1, "x")])])
    assert cli.main(["extract", "--root", str(tmp_path), str(raw / "a-book.pdf")]) == 0
    assert capsys.readouterr().out == "a-book.pdf: unchanged\n"
    assert cli.main(["extract", "--root", str(tmp_path), "--force", str(raw / "a-book.pdf")]) == 0
    assert capsys.readouterr().out == "a-book.pdf: 1 pages, 11 chars via pymupdf (after docling: division by zero)\n"
