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
