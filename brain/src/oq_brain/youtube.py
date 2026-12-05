"""A YouTube channel via yt-dlp, and transcription via video-frames (faster-whisper on the GPU).

Cheap layer (every video): the audio only, transcribed locally. YouTube captions would be cheaper, but their
endpoint answers 429 without a PO token (tested 2026-11-18).
Deep layer (videos a source marks as priority): 720p video, frames, contact sheets and who speaks."""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

from oq_brain.manifest import Item

TABS = ("videos", "streams")
# uvx + @latest: YouTube breaks old yt-dlp versions; node solves the JS challenge
YTDLP = ["uvx", "--from", "yt-dlp[default,curl-cffi]@latest", "yt-dlp", "--js-runtimes", "node",
         "--no-progress", "--no-warnings"]
PAUSE = 3.0


def watch_url(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"


def hms(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def ytdlp(*args: str, cwd: Path | None = None, run=subprocess.run) -> str:
    r = run([*YTDLP, *args], capture_output=True, text=True, check=False, cwd=cwd)
    if r.returncode != 0:
        raise RuntimeError(f"yt-dlp {' '.join(args[-1:])}: {r.stderr.strip()[-400:]}")
    return r.stdout


def channel_items(channel: str, *, run=subprocess.run) -> list[Item]:
    """Every video of the channel's /videos and /streams tabs, newest first."""
    items, seen = [], set()
    for tab in TABS:
        # approximate_date: the flat listing carries an approximate timestamp ("2 weeks ago")
        data = json.loads(ytdlp("--flat-playlist", "-J", "--extractor-args", "youtubetab:approximate_date",
                                f"{channel}/{tab}", run=run))
        for e in data.get("entries") or []:
            if e["id"] in seen:
                continue
            seen.add(e["id"])
            items.append(Item(watch_url(e["id"]), "youtube", "youtube", title=e.get("title") or "",
                              meta={"id": e["id"], "duration": e.get("duration"), "timestamp": e.get("timestamp")}))
    return sorted(items, key=lambda it: -(it.meta["timestamp"] or 0))  # stable: ties keep the tab order


def info(video_id: str, *, run=subprocess.run) -> dict:
    """The metadata that matters: title, date, duration, description, chapters."""
    d = json.loads(ytdlp("-J", "--skip-download", watch_url(video_id), run=run))
    date = d.get("upload_date") or ""
    return {"id": video_id, "title": d.get("title", ""),
            "published": f"{date[:4]}-{date[4:6]}-{date[6:]}" if date else None,
            "duration": d.get("duration"), "description": d.get("description") or "",
            "chapters": [{"start": c["start_time"], "title": c["title"]} for c in d.get("chapters") or []]}


def info_markdown(meta: dict) -> str:
    """The video's info.md; also the text its hash covers (changes with title, description or chapters)."""
    lines = [f"# {meta['title']}", "", f"- Source: {watch_url(meta['id'])}",
             f"- Date: {meta['published']}", f"- Duration: {hms(meta['duration'] or 0)}"]
    if meta["chapters"]:
        lines += ["", "## Chapters", ""]
        lines += [f"- [{hms(c['start'])}]({watch_url(meta['id'])}&t={int(c['start'])}s) {c['title']}"
                  for c in meta["chapters"]]
    lines += ["", "## Description", "", meta["description"].strip()]
    return "\n".join(lines) + "\n"


def video_frames(media: Path, out: Path, *extra: str, run=subprocess.run, which=shutil.which) -> None:
    exe = which("video-frames")
    if not exe:
        raise RuntimeError("video-frames is not on PATH (install it from victor-ai-tools/apps/video-frames)")
    if out.exists():
        shutil.rmtree(out)  # video-frames needs an empty folder; a rerun replaces the previous version
    r = run([exe, str(media), "-o", str(out), "--lang", "en", *extra], capture_output=True, text=True, check=False)
    if r.returncode != 0:
        raise RuntimeError(f"video-frames {media.name}: {r.stderr.strip()[-400:]}")


def transcribe(meta: dict, raw: Path, out: Path, *, vocab: str, run=subprocess.run, which=shutil.which,
               sleep=time.sleep) -> None:
    """Cheap layer: audio -> out/timeline.md (speech only), with `vocab` (names, tickers) as the whisper prompt.
    The audio is deleted at the end."""
    raw.mkdir(parents=True, exist_ok=True)
    ytdlp("-f", "ba", "-o", f"{meta['id']}.%(ext)s", watch_url(meta["id"]), cwd=raw, run=run)
    audio = next(raw.glob(f"{meta['id']}.*"))
    try:
        video_frames(audio, out, "--prompt", f"{vocab}. {meta['title']}", run=run, which=which)
    finally:
        audio.unlink(missing_ok=True)
    sleep(PAUSE)


def deep(meta: dict, raw: Path, out: Path, *, vocab: str, diarize: bool = True, keep_video: bool = False,
         run=subprocess.run, which=shutil.which) -> None:
    """Deep layer: 720p video -> out/ with frames, sheet_NN.jpg and a timeline with speakers."""
    raw.mkdir(parents=True, exist_ok=True)
    video = raw / f"{meta['id']}.mp4"
    if not video.exists():
        ytdlp("-f", "bv*[height<=720][ext=mp4]+ba[ext=m4a]/bv*[height<=720]+ba/b[height<=720]",
              "--merge-output-format", "mp4", "-o", f"{meta['id']}.%(ext)s", watch_url(meta["id"]), cwd=raw, run=run)
    args = ["--interval", "2", "--contact-sheet", "--prompt", f"{vocab}. {meta['title']}"]
    video_frames(video, out, *args, *(["--diarize"] if diarize else []), run=run, which=which)
    if not keep_video:
        video.unlink()
