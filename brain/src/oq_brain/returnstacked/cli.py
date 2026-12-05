"""`oq-brain returnstacked <command>`: the sync, extraction and absorption commands of the Return Stacked source."""
from __future__ import annotations

import argparse
import logging
from datetime import date
from pathlib import Path

from oq_brain import manifest as mf
from oq_brain.returnstacked import PRIVATE, SOURCE, inventory, sync
from oq_brain.web import Fetcher


def _paths(args: argparse.Namespace) -> tuple[Path, Path]:
    root = Path(args.root)
    return root / PRIVATE, root / SOURCE / "catalog.md"


def _failed(lines: list[str]) -> int:
    for line in lines:
        print(f"  failed: {line}")
    return 1 if lines else 0


def _status(args: argparse.Namespace) -> int:
    base, _ = _paths(args)
    f = Fetcher()
    report = sync.status(base, args.only, transcripts=not args.no_transcribe,
                         discover=lambda only: inventory.discover(f, only))
    for key, n in report["pending"].items():
        print(f"  pending {key}: {n}")
    for url in report["gone"]:
        print(f"  gone: {url}")
    if not report["pending"] and not report["gone"]:
        print("Nothing pending.")
    return 0


def _sync(args: argparse.Namespace) -> int:
    base, catalog = _paths(args)
    f = Fetcher()
    with sync.lock(base):
        errors = sync.sync(base, catalog, args.only, f, today=date.today().isoformat(),
                           discover=lambda only: inventory.discover(f, only), verify=args.verify, limit=args.limit,
                           transcripts=not args.no_transcribe, accept_gone=args.accept_gone)
    return _failed([f"{url} ({err})" for url, err in errors])


def _deep(args: argparse.Namespace) -> int:
    base, catalog = _paths(args)
    with sync.lock(base):
        errors = sync.deep(base, catalog, args.ids, force=args.force, diarize=not args.no_diarize,
                           keep_video=args.keep_video)
    return _failed(errors)


def _catalog(args: argparse.Namespace) -> int:
    base, catalog = _paths(args)
    catalog.parent.mkdir(parents=True, exist_ok=True)
    catalog.write_text(sync.render_catalog(mf.load(base / "manifest.json")))
    return 0


def _reextract(args: argparse.Namespace) -> int:
    base, _ = _paths(args)
    done, failed = sync.reextract_pdfs(base)
    print(f"{len(done)} PDFs extracted")
    return _failed(failed)


def _guarded(func):
    """Runs a command; a held lock or a missing setup is a message and exit code 1, not a traceback."""
    def run(args: argparse.Namespace) -> int:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        try:
            return func(args)
        except RuntimeError as e:
            print(e)
            return 1
    return run


def register(sub) -> None:
    rs = sub.add_parser("returnstacked", help="Return Stacked source: sync, extraction, summaries, dossiers")
    cmds = rs.add_subparsers(required=True)
    only = {"type": lambda s: {x for x in s.split(",") if x in sync.SOURCES}, "default": set(sync.SOURCES),
            "help": "sources: site,pdf,youtube (default: all)"}

    def add(name: str, func, help_text: str) -> argparse.ArgumentParser:
        p = cmds.add_parser(name, help=help_text)
        p.add_argument("--root", default=".", help="repository root (default: current directory)")
        p.set_defaults(func=_guarded(func))
        return p

    p = add("status", _status, "what a sync would fetch (cheap listings, no content)")
    p.add_argument("--only", **only)
    p.add_argument("--no-transcribe", action="store_true", help="a missing transcript does not count as pending")
    p = add("sync", _sync, "download and extract new and changed items (network)")
    p.add_argument("--only", **only)
    p.add_argument("--verify", action="store_true", help="download everything again and compare hashes")
    p.add_argument("--limit", type=int, help="process only N pending items (marks nothing as gone)")
    p.add_argument("--no-transcribe", action="store_true", help="videos: metadata only, no transcription")
    p.add_argument("--accept-gone", action="store_true", help="mark items as gone even when many vanish at once")
    p = add("deep", _deep, "frames, contact sheets and speakers for priority videos (network, GPU)")
    p.add_argument("ids", nargs="*", help="YouTube ids (default: priority.txt)")
    p.add_argument("--no-diarize", action="store_true")
    p.add_argument("--keep-video", action="store_true")
    p.add_argument("--force", action="store_true", help="redo a video that already has deep/timeline.md")
    add("catalog", _catalog, f"rewrite {SOURCE}/catalog.md from the manifest")
    add("reextract-pdfs", _reextract, "extract every PDF again from raw/ with [PAGE n] markers (no network)")
