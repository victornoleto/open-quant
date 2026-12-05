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
                   "(p. n, para. n, t=n or frame fNNN)", "1 quote violation(s)"]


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


def test_distill_writes_summaries_skips_unchanged_and_honours_max(tmp_path, capsys, monkeypatch):
    import shutil
    from pathlib import Path

    from oq_brain import books, llm
    from test_books import CONTENT, DATA

    shutil.copytree(Path(__file__).resolve().parents[1] / "sources/books", tmp_path / "brain/sources/books")
    for slug in ("a-book", "b-book", "c-book"):
        _write(tmp_path, f"brain/private/books/extracted/{slug}/content.md", CONTENT)
        _write(tmp_path, f"brain/private/books/extracted/{slug}/meta.json",
               '{"source": "x.pdf", "sha256": "abc", "pages": 2}')

    def distill(content, prompts, **kw):
        if kw["map_model"] == "fail":
            raise llm.LLMError("Not logged in")
        if kw["map_model"] == "quota":
            raise llm.LLMError("You've hit your 5-hour limit · resets 3am")
        clean = {**DATA, "tldr": DATA["tldr"][:2] * 2, "numbers": DATA["numbers"][:1], "topics": ["leverage"]}
        return (clean if kw["reduce_model"] == "clean" else DATA), {
            "calls": 1, "cost_usd": 0.5, "input_tokens": 10, "output_tokens": 5, "seconds": 3.0}

    monkeypatch.setattr(books, "distill", distill)
    root = ["--root", str(tmp_path)]
    assert cli.main(["distill", *root, "--max", "1", "--reduce-model", "clean"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "a-book: 1 calls, 10 in / 5 out tokens, US$ 0.50 API-equivalent, 3 s, 0 alerts", "stopped after --max 1"]
    summary = (tmp_path / "brain/sources/books/summary/a-book.md").read_text()
    assert "alerts:" not in summary and '"pages": 2' in summary

    assert cli.main(["distill", *root, "a-book", "b-book"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("a-book: 1 calls") and out[1].endswith("3 alerts")  # the model changed: distilled again
    assert "alerts: [" in (tmp_path / "brain/sources/books/summary/b-book.md").read_text()
    assert cli.main(["distill", *root, "b-book"]) == 0
    assert capsys.readouterr().out == "b-book: unchanged\n"
    assert cli.main(["distill", *root, "--force", "--map-model", "fail", "c-book"]) == 1
    assert capsys.readouterr().out == "FAILED c-book: Not logged in\n"
    assert cli.main(["distill", *root, "--force", "--map-model", "quota", "a-book", "c-book"]) == 1
    assert capsys.readouterr().out.splitlines() == [  # a spent quota fails every book left: stop at the first
        "FAILED a-book: You've hit your 5-hour limit · resets 3am", "stopped: usage limit reached"]


def test_build_writes_once_and_check_fails_only_when_stale(tmp_path, capsys):
    root = ["--root", str(tmp_path)]
    assert cli.main(["build", *root, "--check"]) == 1
    assert capsys.readouterr().out == "brain/BRAIN.md is out of date: run `uv run oq-brain build`\n"
    assert cli.main(["build", *root]) == 0 and capsys.readouterr().out == "brain/BRAIN.md rebuilt\n"
    assert cli.main(["build", *root]) == 0 and capsys.readouterr().out == ""
    assert cli.main(["build", *root, "--check"]) == 0
