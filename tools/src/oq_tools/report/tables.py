"""Markdown tables for REPORT.md."""

from __future__ import annotations


def _numeric(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def markdown_table(rows: list[dict], columns: list[str], formats: dict[str, str] | None = None) -> str:
    """A markdown table of `columns`; numeric columns are right-aligned, `None` shows as an em dash."""
    formats = formats or {}

    def cell(row: dict, col: str) -> str:
        value = row.get(col)
        if value is None:
            return "—"
        return formats[col].format(value) if col in formats and _numeric(value) else str(value)

    align = ["---:" if any(_numeric(r.get(c)) for r in rows) else "---" for c in columns]
    lines = ["| " + " | ".join(columns) + " |", "|" + "|".join(align) + "|"]
    lines += ["| " + " | ".join(cell(r, c) for c in columns) + " |" for r in rows]
    return "\n".join(lines)
