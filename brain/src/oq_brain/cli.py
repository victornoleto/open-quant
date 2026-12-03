"""oq-brain command line."""
from __future__ import annotations

import argparse
from pathlib import Path

from oq_brain import extract, quotes

BOOKS = Path("brain/private/books")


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


def _extract(args: argparse.Namespace) -> int:
    books = Path(args.root) / BOOKS
    pdfs = [Path(p) for p in args.pdfs] or sorted((books / "raw").glob("*.pdf"))
    failed = 0
    for pdf in pdfs:
        out = books / "extracted" / pdf.stem
        if not args.force and extract.is_current(pdf, out):
            print(f"{pdf.name}: unchanged")
            continue
        try:
            meta = extract.extract(pdf, out)
        except extract.ExtractError as e:
            print(f"FAILED {e}")
            failed += 1
            continue
        notes = f" (after {'; '.join(meta['fallbacks'])})" if meta["fallbacks"] else ""
        print(f"{pdf.name}: {meta['pages']} pages, {meta['chars']} chars via {meta['engine']}{notes}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="oq-brain")
    sub = parser.add_subparsers(required=True)
    check = sub.add_parser("check-quotes", help="quote limits in summaries and dossiers (pre-commit gate)")
    check.add_argument("paths", nargs="*", help="files to check (default: every summary and dossier)")
    check.add_argument("--root", default=".", help="repository root (default: current directory)")
    check.set_defaults(func=_check_quotes)
    ext = sub.add_parser("extract", help="PDF books -> text with [PAGE n] markers (needs oq-brain[extract])")
    ext.add_argument("pdfs", nargs="*", help=f"PDFs to extract (default: every PDF in {BOOKS}/raw)")
    ext.add_argument("--root", default=".", help="repository root (default: current directory)")
    ext.add_argument("--force", action="store_true", help="extract again even when the PDF did not change")
    ext.set_defaults(func=_extract)
    args = parser.parse_args(argv)
    return args.func(args)
