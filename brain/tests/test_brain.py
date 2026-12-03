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
