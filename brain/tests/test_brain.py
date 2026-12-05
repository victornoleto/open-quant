"""BRAIN.md: the generated map of every summary, with the hand-written parts preserved across rebuilds."""
from oq_brain import brain


def _summary(root, source, slug, *, title, topics, tldr, alerts=None, year="2020"):
    path = root / "brain/sources" / source / "summary" / f"{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    extra = f'alerts: {alerts}\n' if alerts else ""
    path.write_text(f'---\nid: book-{slug}\ntitle: "{title}"\nauthors: "A. Author"\nyear: "{year}"\n'
                    f'topics: {topics}\n{extra}---\n\n# {title}\n\n## TL;DR\n\n' + "".join(f"- {t}\n" for t in tldr)
                    + "\n## Key concepts\n\n- not part of the map\n")


def test_first_build_writes_the_scaffold_index_topics_tldr_review_and_pending(tmp_path):
    _summary(tmp_path, "books", "b-book", title="B Book", topics='["momentum", "leverage"]', tldr=["Idea one (p. 2)"],
             alerts='["page p. 9 has no [PAGE 9] marker in the input", "x"]')
    _summary(tmp_path, "books", "a-book", title="A Book", topics='["leverage"]', tldr=["Idea two (p. 4)"])
    (tmp_path / "brain/sources/books/pending.txt").write_text("# comment\nAdaptive Markets, Lo 2017\n")
    text = brain.build(tmp_path)
    assert text.startswith("# BRAIN")
    assert "| `book-a-book` | A Book | 2020 | leverage |" in text
    assert "- **leverage**: `book-a-book`, `book-b-book`" in text and "- **momentum**: `book-b-book`" in text
    assert text.index("### A Book (2020)") < text.index("### B Book (2020)")
    assert "- Idea two (p. 4)" in text and "not part of the map" not in text
    assert "- `book-b-book`: 2 alerts" in text and "- Adaptive Markets, Lo 2017 (books)" in text
    assert "## Tensions between authors" in text


def test_rebuild_keeps_text_outside_the_generated_block_and_check_reports_staleness(tmp_path):
    _summary(tmp_path, "books", "a-book", title="A Book", topics='["leverage"]', tldr=["Idea (p. 1)"])
    path = tmp_path / "brain/BRAIN.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(brain.build(tmp_path).replace("## Tensions between authors", "## Tensions between authors\n\n- mine"))
    assert brain.build(tmp_path) == path.read_text()
    _summary(tmp_path, "books", "c-book", title="C Book", topics='["carry"]', tldr=["New (p. 3)"])
    rebuilt = brain.build(tmp_path)
    assert "- mine" in rebuilt and "C Book" in rebuilt and rebuilt != path.read_text()


def test_no_summaries_yet_gives_an_empty_map(tmp_path):
    text = brain.build(tmp_path)
    assert "## Index (0 entries)" in text and "_None yet._" in text


CURATED = """## Claims x evidence

Hand-written.

| Key | Claim | Status | Study | Date |
|---|---|---|---|---|
| `trend-crisis-alpha` | Trend pays in crises | confirmed | `studies/001-x/REPORT.md` | 2026-12-01 |
| `carry-low-corr` | Carry is uncorrelated | partial | none yet | 2026-12-01 |
| `odd` | Odd | maybe | | |
| `open` | Open | not tested | | |

## After
"""


def test_curated_table_is_parsed_and_checked(tmp_path):
    (tmp_path / "studies/001-x").mkdir(parents=True)
    (tmp_path / "studies/001-x/REPORT.md").write_text("")
    rows = brain.parse_curated(CURATED)
    assert [r["key"] for r in rows] == ["trend-crisis-alpha", "carry-low-corr", "odd", "open"]
    assert rows[0]["study"] == "studies/001-x/REPORT.md" and rows[1]["study"] == "none yet"
    assert brain.curated_alerts(rows, tmp_path) == [
        "claims table: `carry-low-corr` is partial without an existing study in the Study column",
        "claims table: invalid status for `odd`: 'maybe'"]
    assert brain.parse_curated("no table") == [] and brain.parse_curated("## Claims x evidence\n\n| a |\n") == []
    assert brain.parse_curated("## Claims x evidence\n\n| Key |\n|---|\n| `k` |\ntext after\n") == [{"key": "k"}]
    assert brain.parse_curated("## Claims x evidence\n| Key |\n|---|\n| `k` |") == [{"key": "k"}]  # table at the end


def test_build_lists_dossiers_and_reviews_dossier_and_curated_alerts(tmp_path):
    d = tmp_path / "brain/sources/returnstacked/dossier/product-RSST.md"
    d.parent.mkdir(parents=True)
    d.write_text('---\nid: rs-dossier-product-RSST\ntitle: "RSST dossier"\nmembers: ["rs-a", "rs-b"]\n'
                 'alerts: ["x"]\n---\n\n# RSST dossier\n')
    path = tmp_path / "brain/BRAIN.md"
    first = brain.build(tmp_path)
    assert "## Claims x evidence" in first and "| Key | Claim | Status | Study | Date |" in first
    path.write_text(first.replace("|---|---|---|---|---|\n", "|---|---|---|---|---|\n| `k` | K | bad | | |\n", 1))
    text = brain.build(tmp_path)
    assert "## Dossiers (1)" in text and "- `rs-dossier-product-RSST`: RSST dossier (2 summaries)" in text
    assert "- `rs-dossier-product-RSST`: 1 alerts" in text and "- claims table: invalid status for `k`: 'bad'" in text
