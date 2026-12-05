"""Quote gate: limits on literal quotes in versioned summaries, and copied runs against the private extraction."""
from oq_brain import quotes

WORDS = " ".join(f"w{i}" for i in range(30))


def _doc(body: str) -> str:
    return f'---\ntitle: "A quoted title with many words in it here"\n---\n{body}\n'


def test_short_located_quotes_pass_and_frontmatter_code_and_terms_are_ignored():
    body = ('He wrote "leverage is a tool, not a strategy, when costs stay low" (p. 12).\n\n'
            '> Diversification is the only free lunch in this business,\n> as the saying goes. [t=754]\n\n'
            'The so-called "risk parity" idea, and `"' + WORDS + '"` in code.\n\n'
            '```\n"' + WORDS + '"\n```\n'
            'From a chart: “the line goes up and then down again” frame f012.')
    assert quotes.public_violations(_doc(body)) == []


def test_long_quote_missing_locator_and_too_many_quotes():
    body = (f'"{WORDS}" p. 1\n\n"one two three four five" with no locator\n\n'
            '"a b c d" p. 2\n\n> e f g h\n> i j k l p. 3\n')
    assert quotes.public_violations(_doc(body)) == [
        "line 4: quote has 30 words (max 25)",
        "line 6: quote without a locator (p. n, para. n, t=n or frame fNNN)",
        "4 quotes (max 3)",
    ]


def test_copied_run_of_twelve_words_is_reported_once_per_run():
    source = "[PAGE 1]\nAlpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron.\n"
    summary = _doc("In short: alpha beta, gamma delta epsilon zeta eta theta iota kappa lambda mu nu! Then more.")
    assert quotes.copied_runs(summary, source) == ["copied from the source: alpha beta gamma delta epsilon zeta "
                                                   "eta theta iota kappa lambda mu nu"]
    assert quotes.copied_runs(_doc("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda"), source) == []


def test_check_file_adds_the_local_check_only_when_the_extraction_exists(tmp_path):
    summary = tmp_path / "brain/sources/books/summary/book-x-2020.md"
    summary.parent.mkdir(parents=True)
    text = "one two three four five six seven eight nine ten eleven twelve"
    summary.write_text(_doc(f'"{text}"\n\nIn short, {text}.'))
    rel = "brain/sources/books/summary/book-x-2020.md"
    assert quotes.check_file(summary, tmp_path) == [f"{rel}: line 4: quote without a locator (p. n, para. n, t=n or frame fNNN)"]
    extracted = tmp_path / "brain/private/books/extracted/book-x-2020"
    (extracted / "sub").mkdir(parents=True)
    (extracted / "sub/full.txt").write_text(f"[PAGE 1] {text}")
    (extracted / "figure.png").write_bytes(b"\x89PNG")
    assert quotes.check_file(summary, tmp_path)[1] == f"{rel}: copied from the source: {text}"


def test_check_file_prefers_the_unit_input_a_source_keeps_in_units(tmp_path):
    summary = tmp_path / "brain/sources/returnstacked/summary/post-x.md"
    summary.parent.mkdir(parents=True)
    text = "one two three four five six seven eight nine ten eleven twelve"
    summary.write_text(_doc(f"In short, {text}."))
    unit = tmp_path / "brain/private/returnstacked/units/post-x"
    unit.mkdir(parents=True)
    (unit / "input.md").write_text(f"[PARA 1]\n{text}")
    (unit / "summary.json").write_text("{}")
    assert quotes.check_file(summary, tmp_path) == [
        f"brain/sources/returnstacked/summary/post-x.md: copied from the source: {text}"]


def test_dossier_has_no_unit_extraction(tmp_path):
    dossier = tmp_path / "brain/sources/books/dossier/leverage.md"
    dossier.parent.mkdir(parents=True)
    dossier.write_text(_doc("Plain paraphrase."))
    (tmp_path / "brain/private/books/extracted").mkdir(parents=True)
    assert quotes.check_file(dossier, tmp_path) == []


def test_copied_runs_ignore_headings_and_quotes_which_the_public_limits_govern():
    source = "[PAGE 1] Alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron."
    run = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu"
    summary = _doc(f"# {run}\n\n> \"{run}\" (p. 1)\n\nHe said “{run}” p. 1 and \"{run}\" p. 1.")
    assert quotes.copied_runs(summary, source) == []


def test_copied_runs_ignore_formulas_and_runs_of_numbers():
    """A formula or a row of dates is not prose: copying it is not an authorship risk."""
    formula = r"\bar\sigma^2\left(\bar\rho+\frac{1-\bar\rho}{N}\right) x(t)\hat\beta(t|t-1) a b c"
    dates = "23/06/2016 17:01:59-24/06/2016 11:15:07 and 0.1 0.2 0.3 0.4 CL HO RB NG GC LC _C _S _W SB HG CT KC"
    source = f"[PAGE 1]\n{formula}\n{dates}\n"
    summary = _doc(f"$$\n{formula}\n$$\n\nThe estimate ${formula}$ holds.\n\n| {dates} | p. 1 |")
    assert quotes.copied_runs(summary, source) == []


def test_dollar_amounts_do_not_hide_prose_from_the_copy_check():
    run = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu"
    assert quotes.copied_runs(_doc(f"It costs $5 and {run} then $10."), f"[PAGE 1]\n{run}\n") != []


def test_a_paragraph_locator_counts():
    assert quotes.public_violations(_doc('"one two three four five" (para. 7)')) == []


def test_a_quoted_phrase_in_a_heading_is_a_title_not_a_quote():
    text = "---\nid: x\n---\n\n# Managed Futures: “Don’t Call it a Comeback”\n\nbody\n"
    assert quotes.public_violations(text) == []
