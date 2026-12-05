"""`oq-brain returnstacked <command>`: the sync, extraction and absorption commands of the Return Stacked source."""
from __future__ import annotations

import argparse
import logging
import subprocess
from collections import Counter
from datetime import date
from pathlib import Path

from oq_brain import manifest as mf
from oq_brain.returnstacked import PRIVATE, SOURCE, inventory, sync
from oq_brain.books import REDUCE_MODEL as OPUS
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


def _setup(args: argparse.Namespace):
    """(base, manifest, assignment, prompts) for the absorption commands."""
    from oq_brain.returnstacked import distill, units

    base, _ = _paths(args)
    if not (base / "extracted").exists():
        raise RuntimeError(f"local collection missing ({base / 'extracted'}): copy it or run a sync")
    manifest = mf.load(base / "manifest.json")
    return base, manifest, units.plan_units(manifest, base), distill.load_prompts(Path(args.root) / SOURCE)


def _curated(args: argparse.Namespace) -> list[dict]:
    from oq_brain import brain

    path = Path(args.root) / "brain" / "BRAIN.md"
    return brain.parse_curated(path.read_text()) if path.exists() else []


def _total(outs) -> str:
    done = [o.result for o in outs if o.result]
    actions = ", ".join(f"{n} {a}" for a, n in Counter(o.action for o in outs).items())
    return (f"total: {actions or 'nothing'}; in {sum(r.input_tokens for r in done)} out "
            f"{sum(r.output_tokens for r in done)} tokens, US$ {sum(r.cost_usd for r in done):.2f} API-equivalent, "
            f"{sum(r.seconds for r in done):.0f} s, {sum(len(o.alerts) for o in outs if o.result)} alerts")


def _dossier(args: argparse.Namespace) -> int:
    from oq_brain.returnstacked import dossier

    base, _ = _paths(args)
    root = Path(args.root)
    outs = dossier.run(root, base, _curated(args), dossier.load_prompts(root / SOURCE), model=args.model,
                       dry_run=args.dry_run)
    print(_total(outs))
    return 1 if any(o.action == "failed" for o in outs) else 0


def _distill(args: argparse.Namespace) -> int:
    from oq_brain.returnstacked import distill

    base, manifest, assignment, prompts = _setup(args)
    unknown = sorted(set(args.ids) - {u.slug for u in assignment.units})
    if unknown:
        print("no unit with id: " + ", ".join(unknown))
        return 2
    outs = distill.run(assignment, manifest, base, Path(args.root), prompts, only=args.ids or None, limit=args.max,
                       dry_run=args.dry_run, force=args.force, model=args.model,
                       curated=[r["key"] for r in _curated(args) if r.get("key")])
    print(_total(outs))
    return 1 if any(o.action == "failed" for o in outs) else 0


def _alerts(args: argparse.Namespace) -> int:
    from oq_brain.returnstacked import distill

    base, _, assignment, prompts = _setup(args)
    outs = distill.recompute(assignment, base, Path(args.root), prompts)
    print(f"{len(outs)} summaries recomputed, {sum(len(o.alerts) for o in outs)} alerts")
    return 0


def _update(args: argparse.Namespace) -> int:
    """The full round (the weekly timer runs this one). Never commits: prints what to review and the `git add`."""
    from oq_brain.returnstacked import update

    base, catalog = _paths(args)
    f = Fetcher()

    def sync_fn(base_: Path) -> list:
        return sync.sync(base_, catalog, set(sync.SOURCES), f, today=date.today().isoformat(),
                         discover=lambda only: inventory.discover(f, only))

    with sync.lock(base):
        text, todo = update.run(Path(args.root), base, today=date.today(), sync_fn=None if args.no_sync else sync_fn,
                                deep_fn=lambda base_, ids: sync.deep(base_, catalog, ids), max_items=args.max_items,
                                model=args.model, dry_run=args.dry_run)
    print(text)
    if args.notify and todo:
        try:
            subprocess.run(["notify-send", "Return Stacked", text.split("\n", 1)[0]], check=False)
        except OSError:
            pass  # no notify-send (server, no desktop session): the journal is enough
    return 0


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
    p = add("distill", _distill, "units -> English summaries in brain/sources/returnstacked/summary (claude -p)")
    p.add_argument("ids", nargs="*", help="only these units (default: all)")
    p.add_argument("--max", type=int, help="at most N calls this run (a quota ceiling); the rest stays pending")
    p.add_argument("--model", help="force a model (default: Opus for videos and PDFs, Sonnet for the rest)")
    p.add_argument("--dry-run", action="store_true", help="list what would be distilled, without calling or writing")
    p.add_argument("--force", action="store_true", help="distill again even when nothing changed")
    p = add("dossier", _dossier, "summaries -> one dossier per product and topic (claude -p, Opus)")
    p.add_argument("--model", default=OPUS, help=f"model (default: {OPUS})")
    p.add_argument("--dry-run", action="store_true", help="list what would be written, without calling or writing")
    p = add("update", _update, "weekly round: sync, deep, summaries, dossiers, BRAIN.md, catalog and digest")
    p.add_argument("--dry-run", action="store_true", help="no sync, model call, deep or write")
    p.add_argument("--no-sync", action="store_true", help="skip the sync (a backfill of summaries)")
    p.add_argument("--max-items", type=int, default=25, help="summaries per round (default: 25)")
    p.add_argument("--model", help="force a model (default: Opus for videos, PDFs and dossiers, Sonnet for the rest)")
    p.add_argument("--notify", action="store_true", help="notify-send at the end when there is something to review")
    add("alerts", _alerts, "recompute every summary's alerts from the stored model JSON (no call)")
