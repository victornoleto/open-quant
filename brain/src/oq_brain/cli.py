"""oq-brain command line."""
from __future__ import annotations

import argparse
from pathlib import Path

from oq_brain import quotes


def _check_quotes(args: argparse.Namespace) -> int:
    root = Path(args.root)
    paths = [root / p for p in args.paths] or sorted(
        p for kind in ("summary", "dossier") for p in root.glob(f"brain/sources/*/{kind}/*.md"))
    violations = [v for p in paths for v in quotes.check_file(p, root)]
    for v in violations:
        print(v)
    if violations:
        print(f"{len(violations)} quote violation(s)")
    return 1 if violations else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="oq-brain")
    sub = parser.add_subparsers(required=True)
    check = sub.add_parser("check-quotes", help="quote limits in summaries and dossiers (pre-commit gate)")
    check.add_argument("paths", nargs="*", help="files to check (default: every summary and dossier)")
    check.add_argument("--root", default=".", help="repository root (default: current directory)")
    check.set_defaults(func=_check_quotes)
    args = parser.parse_args(argv)
    return args.func(args)
