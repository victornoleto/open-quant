"""YouTube via yt-dlp and transcription via video-frames, with the subprocess runner injected."""
import json
import subprocess

import pytest

from oq_brain import youtube
from oq_brain.manifest import Item


class Run:
    """Fake subprocess.run: answers yt-dlp from a function and creates the files a real run would."""

    def __init__(self, answer=lambda args: "", code=0, on_media=None):
        self.answer, self.code, self.on_media, self.calls = answer, code, on_media, []

    def __call__(self, cmd, capture_output, text, check, cwd=None):
        self.calls.append((cmd, cwd))
        if cmd[0] != "video-frames" and "-o" in cmd and cwd is not None:   # a download
            name = cmd[cmd.index("-o") + 1].replace("%(ext)s", "m4a" if "ba" in cmd else "mp4")
            (cwd / name).write_bytes(b"media")
        return subprocess.CompletedProcess(cmd, self.code, self.answer(cmd), "boom" if self.code else "")


def test_channel_items_newest_first_across_tabs():
    tabs = {"videos": [{"id": "v1", "timestamp": 300, "title": "One"}, {"id": "v2", "timestamp": 100},
                       {"id": "v3", "timestamp": None}],
            "streams": [{"id": "s1", "timestamp": 200}, {"id": "v1", "timestamp": 300}]}
    run = Run(lambda cmd: json.dumps({"entries": tabs[cmd[-1].rsplit("/", 1)[1]]}))
    items = youtube.channel_items("https://www.youtube.com/@Chan", run=run)
    assert [it.meta["id"] for it in items] == ["v1", "s1", "v2", "v3"]   # ties keep the tab order
    assert items[0] == Item("https://www.youtube.com/watch?v=v1", "youtube", "youtube", title="One",
                            meta={"id": "v1", "duration": None, "timestamp": 300})


def test_ytdlp_failure_raises_with_the_tail_of_stderr():
    with pytest.raises(RuntimeError, match="yt-dlp https://x: boom"):
        youtube.ytdlp("-J", "https://x", run=Run(code=1))


def test_info_and_its_markdown():
    answer = {"title": "Carry", "upload_date": "20250102", "duration": 3725, "description": " text \n",
              "chapters": [{"start_time": 90.0, "title": "Carry"}]}
    meta = youtube.info("v1", run=Run(lambda cmd: json.dumps(answer)))
    assert meta == {"id": "v1", "title": "Carry", "published": "2025-01-02", "duration": 3725, "description": " text \n",
                    "chapters": [{"start": 90.0, "title": "Carry"}]}
    md = youtube.info_markdown(meta)
    assert "- Duration: 01:02:05" in md and "[00:01:30](https://www.youtube.com/watch?v=v1&t=90s) Carry" in md
    bare = youtube.info("v2", run=Run(lambda cmd: json.dumps({})))
    assert bare["published"] is None and "## Chapters" not in youtube.info_markdown(bare)


def test_transcribe_downloads_audio_runs_video_frames_with_the_vocabulary_and_deletes_the_audio(tmp_path):
    run = Run()
    out = tmp_path / "out"
    out.mkdir()                                    # video-frames needs an empty folder: an old one is replaced
    youtube.transcribe({"id": "v1", "title": "T"}, tmp_path / "raw", out, vocab="RSST", run=run,
                       which=lambda exe: exe, sleep=lambda s: None)
    frames = run.calls[-1][0]
    assert frames[:4] == ["video-frames", str(tmp_path / "raw" / "v1.m4a"), "-o", str(out)]
    assert frames[-2:] == ["--prompt", "RSST. T"] and not out.exists()
    assert list((tmp_path / "raw").iterdir()) == []


def test_deep_keeps_the_video_on_request_and_skips_a_download_it_already_has(tmp_path):
    run = Run()
    youtube.deep({"id": "v1", "title": "T"}, tmp_path / "raw", tmp_path / "out", vocab="V", keep_video=True,
                 run=run, which=lambda exe: exe)
    assert (tmp_path / "raw" / "v1.mp4").exists() and "--diarize" in run.calls[-1][0]
    youtube.deep({"id": "v1", "title": "T"}, tmp_path / "raw", tmp_path / "out", vocab="V", diarize=False,
                 run=run, which=lambda exe: exe)
    assert len(run.calls) == 3 and "--diarize" not in run.calls[-1][0] and not (tmp_path / "raw" / "v1.mp4").exists()


def test_video_frames_missing_or_failing_raises(tmp_path):
    media = tmp_path / "a.m4a"
    with pytest.raises(RuntimeError, match="video-frames is not on PATH"):
        youtube.video_frames(media, tmp_path / "o", run=Run(), which=lambda exe: None)
    with pytest.raises(RuntimeError, match="video-frames a.m4a: boom"):
        youtube.video_frames(media, tmp_path / "o", run=Run(code=1), which=lambda exe: exe)


def test_hms():
    assert youtube.hms(3725.9) == "01:02:05"
