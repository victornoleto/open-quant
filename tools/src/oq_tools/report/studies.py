"""Validates each study's REPORT.md frontmatter and generates studies/README.md from it.

Run from the repository root: `uv run python -m oq_tools.report.studies` writes the index, `--check` fails when it is
stale (the pre-commit hook runs it).
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import yaml

# The study groups, in research order: each is a folder `studies/<group>/NNN-slug/`, numbered from 000 per group, and
# the REPORT's `series` names its group. `portfolio` joins studies of the other groups.
SERIES = ("foundation", "static-leverage", "return-stacking", "trend-sleeve", "composer", "portfolio", "brazil",
          "systematic", "intraday", "replications")
STATUS = ("draft", "published")
REQUIRED = ("title", "slug", "date", "status", "language", "series")
COMMAND = "uv run python -m oq_tools.report.studies"


def frontmatter(report: Path) -> dict:
    """The validated frontmatter of a study's REPORT.md. Raises `ValueError` naming the file and the field."""
    match = re.match(r"---\n(.*?)\n---\n", Path(report).read_text(), re.S)
    if not match:
        raise ValueError(f"{report}: no YAML frontmatter between --- lines (see the REPORT.md pattern)")
    front = yaml.safe_load(match.group(1)) or {}
    for field in REQUIRED:
        if not front.get(field):
            raise ValueError(f"{report}: frontmatter field '{field}' is missing")
    folder = Path(report).parent
    if front["slug"] != f"{folder.parent.name}/{folder.name}":
        raise ValueError(f"{report}: slug '{front['slug']}' differs from <group>/<folder>, "
                         f"'{folder.parent.name}/{folder.name}'")
    if front["series"] not in SERIES:
        raise ValueError(f"{report}: series '{front['series']}' is not one of {', '.join(SERIES)}")
    if front["series"] != folder.parent.name:
        raise ValueError(f"{report}: series '{front['series']}' differs from its group folder '{folder.parent.name}'")
    if front["status"] not in STATUS:
        raise ValueError(f"{report}: status '{front['status']}' is not one of {', '.join(STATUS)}")
    return front


def index(studies: Path) -> str:
    """studies/README.md: one section per series (fixed order), one subsection per first topic."""
    fronts = [frontmatter(p) for p in sorted(Path(studies).glob("*/*/REPORT.md"))]
    lines = ["# Studies", "", f"Generated from each REPORT.md frontmatter by `{COMMAND}`; do not edit by hand."]
    for series in SERIES:
        group = [f for f in fronts if f["series"] == series]
        if not group:
            continue
        lines += ["", f"## {series}"]
        topics: dict[str, list[dict]] = {}
        for f in group:
            topics.setdefault((f.get("topics") or ["other"])[0], []).append(f)
        for topic, items in topics.items():
            lines += ["", f"### {topic}", ""]
            lines += [f"- [{f['slug'][:f['slug'].index('/') + 4]} · {f['title']}]({f['slug']}/REPORT.md) — {f['status']}" for f in items]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail when studies/README.md is stale")
    parser.add_argument("--root", default="studies", help="the studies folder")
    args = parser.parse_args(argv)
    target = Path(args.root) / "README.md"
    text = index(Path(args.root))
    if args.check:
        if not target.exists() or target.read_text() != text:
            print(f"{target} is stale; run: {COMMAND}")
            return 1
        return 0
    target.write_text(text)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
