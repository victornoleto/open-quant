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
