"""Study frontmatter validation and the generated studies/README.md."""

import pytest

from oq_tools.report import studies

FRONT = {"title": "A study", "date": "2026-12-01", "status": "draft", "language": "en", "topics": "[storage, duckdb]"}


def make(root, folder, group="foundation", **over):
    fields = {**FRONT, "slug": f"{group}/{folder}", "series": group, **over}
    body = "".join(f"{k}: {v}\n" for k, v in fields.items() if v is not None)
    (root / group / folder).mkdir(parents=True)
    path = root / group / folder / "REPORT.md"
    path.write_text(f"---\n{body}---\n\n# Title\n")
    return path


def test_valid_frontmatter(tmp_path):
    front = studies.frontmatter(make(tmp_path, "000-x"))
    assert front["slug"] == "foundation/000-x" and front["topics"] == ["storage", "duckdb"]


@pytest.mark.parametrize("field", ["title", "slug", "date", "status", "language", "series"])
def test_missing_field_names_file_and_field(tmp_path, field):
    path = make(tmp_path, "000-x", **{field: None})
    with pytest.raises(ValueError, match=rf"REPORT.md.*{field}"):
        studies.frontmatter(path)


@pytest.mark.parametrize("over, word", [({"slug": "foundation/001-other"}, "slug"), ({"slug": "000-x"}, "slug"),
                                        ({"series": "portfolio"}, "series"), ({"status": "done"}, "status")])
def test_bad_values(tmp_path, over, word):
    with pytest.raises(ValueError, match=word):
        studies.frontmatter(make(tmp_path, "000-x", **over))


def test_unknown_group_folder(tmp_path):
    with pytest.raises(ValueError, match="series"):
        studies.frontmatter(make(tmp_path, "000-x", group="crypto"))


def test_no_frontmatter(tmp_path):
    (tmp_path / "foundation" / "000-x").mkdir(parents=True)
    (tmp_path / "foundation" / "000-x" / "REPORT.md").write_text("# Title\n")
    with pytest.raises(ValueError, match="frontmatter"):
        studies.frontmatter(tmp_path / "foundation" / "000-x" / "REPORT.md")


def test_index_groups_by_series_in_order_then_first_topic(tmp_path):
    make(tmp_path, "000-b", group="trend-sleeve", title="Bee", topics="[rotation]")
    make(tmp_path, "000-a", title="Ay")
    make(tmp_path, "001-c", title="Cee", status="published", topics="[]")
    (tmp_path / "README.md").write_text("old")
    text = studies.index(tmp_path)
    assert text.index("## foundation") < text.index("## trend-sleeve")
    assert "### storage\n\n- [foundation/000 · Ay](foundation/000-a/REPORT.md) — draft" in text
    assert "### other\n\n- [foundation/001 · Cee](foundation/001-c/REPORT.md) — published" in text
    assert "### rotation\n\n- [trend-sleeve/000 · Bee](trend-sleeve/000-b/REPORT.md) — draft" in text


def test_main_writes_then_check_passes(tmp_path, capsys):
    make(tmp_path, "000-a")
    assert studies.main(["--check", "--root", str(tmp_path)]) == 1
    assert "uv run python -m oq_tools.report.studies" in capsys.readouterr().out
    assert studies.main(["--root", str(tmp_path)]) == 0
    assert studies.main(["--check", "--root", str(tmp_path)]) == 0


def test_groups_follow_the_research_order(tmp_path):
    for i, g in enumerate(["portfolio", "trend-sleeve", "return-stacking", "static-leverage"]):
        make(tmp_path, f"00{i}-s", group=g, title=g)
    text = studies.index(tmp_path)
    order = [text.index(f"## {g}") for g in ("static-leverage", "return-stacking", "trend-sleeve", "portfolio")]
    assert order == sorted(order)
