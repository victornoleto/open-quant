"""oq-brain command line."""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from oq_brain import books, brain, extract, llm, quotes
from oq_brain.returnstacked import cli as returnstacked_cli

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


def _distill(args: argparse.Namespace) -> int:
    root = Path(args.root)
    extracted = root / BOOKS / "extracted"
    prompts = books.load_prompts(root / "brain/sources/books")
    slugs = args.slugs or sorted(p.name for p in extracted.glob("*") if (p / "content.md").exists())
    done = failed = 0
    for slug in slugs:
        if args.max is not None and done >= args.max:
            print(f"stopped after --max {args.max}")
            break
        content = (extracted / slug / "content.md").read_text()
        source = json.loads((extracted / slug / "meta.json").read_text())
        out = root / "brain/sources/books/summary" / f"{slug}.md"
        sha = books.input_sha(content, prompts, args.map_model, args.reduce_model)
        if not args.force and out.exists() and books.input_sha_of(out.read_text()) == sha:
            print(f"{slug}: unchanged")
            continue
        try:
            data, usage = books.distill(content, prompts, map_model=args.map_model, reduce_model=args.reduce_model)
        except llm.LLMError as e:
            print(f"FAILED {slug}: {e}")
            failed += 1
            if "limit" in str(e).lower():  # a spent subscription quota fails every book left: stop and rerun later
                print("stopped: usage limit reached")
                break
            continue
        done += 1
        meta = {"source": {"pdf": source["source"], "sha256": source["sha256"], "pages": source["pages"]},
                "distilled": {"date": date.today().isoformat(), "input_sha256": sha, "schema": books.SCHEMA_VERSION,
                              "models": [args.map_model, args.reduce_model], **usage}}
        found = books.alerts(data, content, books.render(data, slug=slug, meta=meta), prompts)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(books.render(data, slug=slug, meta={**meta, "alerts": found} if found else meta))
        print(f"{slug}: {usage['calls']} calls, {usage['input_tokens']} in / {usage['output_tokens']} out tokens, "
              f"US$ {usage['cost_usd']:.2f} API-equivalent, {usage['seconds']:.0f} s, {len(found)} alerts")
    return 1 if failed else 0


def _build(args: argparse.Namespace) -> int:
    path = Path(args.root) / "brain" / "BRAIN.md"
    text = brain.build(Path(args.root))
    current = path.read_text() if path.exists() else ""
    if args.check:
        if text != current:
            print("brain/BRAIN.md is out of date: run `uv run oq-brain build`")
            return 1
        return 0
    if text != current:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        print("brain/BRAIN.md rebuilt")
    return 0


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
    dis = sub.add_parser("distill", help="extracted books -> summaries in brain/sources/books/summary (claude -p)")
    dis.add_argument("slugs", nargs="*", help="extracted books to distill (default: all)")
    dis.add_argument("--root", default=".", help="repository root (default: current directory)")
    dis.add_argument("--max", type=int, help="stop after this many new summaries (a quota ceiling per run)")
    dis.add_argument("--force", action="store_true", help="distill again even when nothing changed")
    dis.add_argument("--map-model", default=books.MAP_MODEL)
    dis.add_argument("--reduce-model", default=books.REDUCE_MODEL)
    dis.set_defaults(func=_distill)
    bld = sub.add_parser("build", help="rebuild brain/BRAIN.md from the summaries")
    bld.add_argument("--root", default=".", help="repository root (default: current directory)")
    bld.add_argument("--check", action="store_true", help="write nothing; fail when BRAIN.md is out of date")
    bld.set_defaults(func=_build)
    returnstacked_cli.register(sub)
    args = parser.parse_args(argv)
    return args.func(args)
