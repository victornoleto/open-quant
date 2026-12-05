"""One update round (the weekly timer runs it): sync -> deep for new videos -> summaries -> dossiers -> BRAIN.md ->
catalog -> digest -> what to review. Never commits: it prints the `git add` with explicit paths. With nothing new,
the next round says "nothing to do"."""
from __future__ import annotations

import difflib
import subprocess
from collections import Counter
from datetime import date
from pathlib import Path

from oq_brain import brain, llm, manifest as mf
from oq_brain.returnstacked import SOURCE, digest, distill, dossier, sync, units
from oq_brain.youtube import watch_url


def manifest_diff(before: dict, after: dict) -> tuple[list[str], list[str]]:
    """New: absent or gone before, alive now. Changed: another sha256."""
    gone = {u for u, e in before.items() if e.get("status") == "gone"}
    live = [u for u, e in after.items() if e.get("status") != "gone"]
    new = sorted(u for u in live if u not in before or u in gone)
    changed = sorted(u for u in live if u in before and u not in gone
                     and before[u].get("sha256") != after[u].get("sha256"))
    return new, changed


def fund_texts(manifest: dict, base: Path) -> dict[str, str]:
    """Fund page URL -> stable text of its local file (what the manifest hash covers)."""
    out = {}
    for url, e in manifest.items():
        path = base / e.get("path", "-")
        if e.get("kind") == "etfs-page" and path.is_file():
            out[url] = sync.stable_text(path.read_text())
    return out


def fund_diffs(changed: list[str], before: dict[str, str], after: dict[str, str]) -> dict[str, str]:
    diffs = {}
    for url in changed:
        if url in after:
            lines = difflib.unified_diff(before.get(url, "").splitlines(), after[url].splitlines(), "before", "after",
                                         n=1, lineterm="")
            if diff := "\n".join(lines):
                diffs[url] = diff
    return diffs


def queue_deep(base: Path, manifest: dict, ids: list[str], today: date) -> None:
    """New videos that ask for the deep layer join priority.txt with the round's mark (a manual deep finds them)."""
    path = base / "priority.txt"
    text = path.read_text() if path.exists() else ""
    listed = {line.split("#")[0].strip() for line in text.splitlines()}
    lines = []
    for vid in ids:
        if vid not in listed:
            e = manifest.get(watch_url(vid), {})
            lines.append(f"{vid}  # auto {today.isoformat()}, {e.get('title', '')}, "
                         f"{round(units._duration(e) / 60)} min")
    if lines:
        path.write_text(text + ("\n" if text and not text.endswith("\n") else "") + "\n".join(lines) + "\n")


def git_add(root: Path, run=subprocess.run) -> str:
    """`git add` of the changed versioned files of this source and BRAIN.md; empty without git or changes."""
    try:
        proc = run(["git", "status", "--porcelain", "--untracked-files=all", "--", str(SOURCE), "brain/BRAIN.md"],
                   cwd=root, capture_output=True, text=True, check=False)
    except OSError:
        return ""
    paths = [line[3:].split(" -> ")[-1] for line in proc.stdout.splitlines()] if proc.returncode == 0 else []
    return "git add " + " ".join(paths) if paths else ""


def _tally(outcomes: list[distill.Outcome]) -> str:
    counts = Counter(o.action for o in outcomes if o.action not in ("kept", "recomputed"))
    return ", ".join(f"{n} {a}" for a, n in counts.items())


def run(root: Path, base: Path, *, today: date, sync_fn, deep_fn, max_items: int = 25, model: str | None = None,
        dry_run: bool = False, call=llm.call, git=git_add) -> tuple[str, bool]:
    """One round; returns (review text, something to review). `dry_run` does not sync, call the model, run deep nor
    write anything. `sync_fn(base)` returns the failed items; `deep_fn(base, ids)` the failed videos."""
    problems: list[str] = []
    before = mf.load(base / "manifest.json")
    texts_before = fund_texts(before, base)
    if not dry_run and sync_fn and (errors := sync_fn(base)):
        problems.append(f"sync failed for {len(errors)} items; the rest ran on the local collection")
    if not (base / "extracted").exists():
        return "local collection missing: run `oq-brain returnstacked sync`", False
    after = mf.load(base / "manifest.json")
    new, changed = manifest_diff(before, after)
    assignment = units.plan_units(after, base)
    deep_ids = [v for v in units.deep_candidates(after, assignment) if watch_url(v) in set(new)]
    if deep_ids and not dry_run:
        queue_deep(base, after, deep_ids, today)
        if failed := deep_fn(base, deep_ids):
            problems.append("deep failed: " + "; ".join(failed))
        after = mf.load(base / "manifest.json")
        assignment = units.plan_units(after, base)

    brain_path = root / "brain" / "BRAIN.md"
    curated = brain.parse_curated(brain_path.read_text()) if brain_path.exists() else []
    outs = distill.run(assignment, after, base, root, distill.load_prompts(root / SOURCE), call=call, limit=max_items,
                       dry_run=dry_run, model=model, curated=[r["key"] for r in curated if r.get("key")],
                       today=today.isoformat())
    doss = dossier.run(root, base, curated, dossier.load_prompts(root / SOURCE), model=model or distill.OPUS,
                       call=call, dry_run=dry_run, today=today.isoformat())
    text = brain.build(root)
    brain_changed = not brain_path.exists() or brain_path.read_text() != text
    if brain_changed and not dry_run:
        brain_path.parent.mkdir(parents=True, exist_ok=True)
        brain_path.write_text(text)
    catalog, cat_path = sync.render_catalog(after), root / SOURCE / "catalog.md"
    cat_changed = not cat_path.exists() or cat_path.read_text() != catalog
    if cat_changed and not dry_run:
        cat_path.parent.mkdir(parents=True, exist_ok=True)
        cat_path.write_text(catalog)
    gen = [o.slug for o in outs if o.action == "written"]
    wants_digest = bool(new or changed or gen or any(o.action == "written" for o in doss))
    digest_path = None
    if wants_digest and not dry_run:
        digest_path = digest.write(root, base, today, new=new, changed=changed,
                                   fund_diffs=fund_diffs(changed, texts_before, fund_texts(after, base)),
                                   deep_ids=deep_ids, outcomes=outs, dossiers=doss, manifest=after,
                                   assignment=assignment, curated=curated, model=model or distill.OPUS, call=call)

    lines = list(problems)
    if new or changed:
        lines.append(f"collection: {len(new)} new, {len(changed)} changed")
    if deep_ids:
        lines.append(f"deep: {', '.join(deep_ids)}" + (" (listed only)" if dry_run else ""))
    lines += [f"{name}: {t}" for name, t in (("summaries", _tally(outs)), ("dossiers", _tally(doss))) if t]
    lines += [f"{name}: {'would change' if dry_run else 'updated'}"
              for name, c in (("BRAIN.md", brain_changed), ("catalog.md", cat_changed)) if c]
    if digest_path:
        lines.append(f"digest: {digest_path.relative_to(root)}")
    alerted = (sum(bool(o.alerts) for o in outs if o.action == "written"),
               sum(bool(o.alerts) for o in doss if o.action == "written"))
    if any(alerted):
        lines.append(f"alerts: {alerted[0]} summaries, {alerted[1]} dossiers (see the digest)")
    if fresh := digest.new_theses(root, gen, [r["key"] for r in curated if r.get("key")]):
        lines.append(f"new claims without status: {len(fresh)} (see the digest)")
    if not lines:
        return "nothing to do", False
    pending = sum(o.action == "pending" for o in outs)
    bits = [f"{len(new)} new" * bool(new), f"{len(changed)} changed" * bool(changed), f"{len(gen)} summaries" * bool(gen),
            f"{pending} pending" * bool(pending), "digest" * bool(digest_path), "failures" * bool(problems)]
    head = (f"Return Stacked update of {today.isoformat()}{' (dry run)' if dry_run else ''}: "
            + (", ".join(b for b in bits if b) or "see below"))
    add = git(root)
    return "\n".join([head, *(f"- {line}" for line in lines), *([add] if add else [])]), True
