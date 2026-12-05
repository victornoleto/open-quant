# brain

Knowledge absorbed from books, sites and videos, distilled into summaries in our own words with a verifiable
locator on every claim. Studies read it as hypotheses to test, never as conclusions.

## Layers

| Layer | Content | Where | Versioned |
|---|---|---|---|
| raw | PDF, audio/video, HTML | `brain/private/<source>/raw/` | no (copyright, size) |
| extracted | literal text with markers (`[PAGE n]`, `[HH:MM:SS]`, `frame fNNN`), figures, tables | `brain/private/<source>/extracted/` | no |
| summary | one per unit (book, video, post, PDF): frontmatter + validated JSON rendered as Markdown | `brain/sources/<source>/summary/` | yes |
| dossier | per topic or product, across the summaries of one source | `brain/sources/<source>/dossier/` | yes |
| BRAIN | all sources: index, topic -> entries, tensions between authors, claim x evidence table | `brain/BRAIN.md` | yes |

Each source keeps a `manifest.json` (URL or file -> hash, status, dates) in `brain/private/<source>/`; the versioned
listing is `catalog.md`.

## Quote limit

At most 25 words per literal quote and 3 quotes per file, each with a locator (`p. 12`, `para. 4` in web text, `t=754`, `frame f012`).
Everything else is paraphrase. `oq-brain check-quotes` enforces it in the pre-commit hook; where
`brain/private/<source>/extracted/<unit>/` exists it also fails on any run of 12+ words copied from the source
without quotation marks.

## Package

`oq_brain` uses the standard library only and never imports `oq_data` or `oq_tools`.

| Module | Role |
|---|---|
| `llm` | isolated `claude -p` call (no user hooks, MCP or session; optional JSON schema; Read on one folder at most) |
| `manifest` | incremental sync bookkeeping: pending items, vanished items, partial listings, recording a fetch |
| `checks` | deterministic alerts of a summary against its input: locators, numbers, cited ids, topics |
| `quotes` | the quote gate |
| `extract` | PDF -> Markdown with `[PAGE n]` before each PDF page (Docling, PyMuPDF fallback; extra `oq-brain[extract]`) |
| `brain` | builds `brain/BRAIN.md`: index, topics, TL;DR by entry, review queue, pending units |
| `web` | polite HTTP (robots.txt, Crawl-delay, retries; `requests`, extra `oq-brain[sync]`), canonical URLs, PDF and YouTube links |
| `youtube` | channel listing (yt-dlp), metadata, transcription and deep layer (video-frames, local GPU) |
| `returnstacked` | the Return Stacked source: inventory, incremental sync, units, distill, dossiers, digest, weekly update |
| `books` | book summaries: single pass up to 100k characters, map-reduce in 100k parts above (keeps page locators accurate); alerts; Markdown rendering |

Book prompts, schema and topic vocabulary live in `brain/sources/books/` (`prompts/`, `topics.txt`). A book summary
cites `p. n` as the PDF page, not the printed one.

```sh
uv run oq-brain check-quotes            # every summary and dossier
uv sync --extra extract                 # once, for extraction (Docling pulls torch)
uv run oq-brain extract                 # brain/private/books/raw/*.pdf -> extracted/, skips unchanged PDFs
uv run oq-brain distill --max 5         # extracted books -> summaries, skips unchanged inputs
uv run oq-brain build                   # brain/BRAIN.md (the pre-commit hook runs --check)
uv run pytest brain/tests
```

## Return Stacked source

Material the issuer publishes (two websites, their PDFs, webinar pages and the YouTube channel), summarized as
hypotheses to test. Raw and extracted files, the manifest, `priority.txt` and each unit's exact input and model JSON
live in `brain/private/returnstacked/`; summaries, dossiers, digests, prompts and `catalog.md` live in
`brain/sources/returnstacked/`.

- **Sync** is incremental: an item is pending when it is new, missing locally or has a newer `lastmod`; the hash is
  the sha256 of the normalized Markdown of the main content (stable text only on fund pages), and `changed_at` moves
  only with it. It honors robots.txt and Crawl-delay (10 s: a full sync takes ~35 min) and holds back when more than
  5% of a listing vanishes at once (`--accept-gone` when real).
- **Units**: one summary per post, review, page, PDF, podcast (official transcript, aligned to its video) or long
  video; short videos are cuts of a long one or join a yearly batch. Web text is cited as `para. n` (the unit input
  numbers its paragraphs), PDFs as `p. n`, speech as `t=n`, slides as `frame fNNN`.
- **Distill** runs `claude -p` (Opus for videos and PDFs, Sonnet for the rest) only when the hash of the input, prompt,
  schema or model changes, and stops at the first spent-quota error. Alerts never block: they go to the frontmatter
  and the BRAIN review queue; `alerts` recomputes them from the stored JSON without a call.
- **Dossiers** sum the summaries per product and topic; the **digest** of a round says what changes for the studies.
  The hand-written `Claims x evidence` table in BRAIN.md is the only place a claim gets a status.

```sh
uv sync --extra extract --extra sync                    # once: Docling, requests, lxml
uv run oq-brain returnstacked status                    # what a sync would fetch (cheap listings)
uv run oq-brain returnstacked sync                      # download and extract the pending items
uv run oq-brain returnstacked deep                      # frames and speakers for priority.txt (GPU)
uv run oq-brain returnstacked distill --max 25          # summaries, newest first, at most 25 calls
uv run oq-brain returnstacked dossier                   # dossiers per product and topic
uv run oq-brain returnstacked update                    # the weekly round; prints the `git add`, never commits
```

Weekly timer (user unit, no sudo; with `Linger=yes` it runs without a session):

```sh
systemctl --user link $PWD/brain/systemd/returnstacked-update.service
systemctl --user enable --now $PWD/brain/systemd/returnstacked-update.timer
journalctl --user -u returnstacked-update -n 40
```
