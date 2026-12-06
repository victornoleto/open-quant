"""Report tables: markdown with numbers right-aligned."""

from oq_tools.report.tables import markdown_table


def test_markdown_table_aligns_numbers():
    rows = [{"a": "x", "b": 1.5}]
    assert markdown_table(rows, ["a", "b"], {"b": "{:.2f}"}) == "| a | b |\n|---|---:|\n| x | 1.50 |"


def test_markdown_table_none_is_a_dash_and_unformatted_numbers_use_str():
    rows = [{"a": None, "b": 3}, {"a": "y", "b": None}]
    assert markdown_table(rows, ["a", "b"]) == "| a | b |\n|---|---:|\n| — | 3 |\n| y | — |"


def test_markdown_table_ignores_booleans_as_numbers():
    assert markdown_table([{"ok": True}], ["ok"]) == "| ok |\n|---|\n| True |"
