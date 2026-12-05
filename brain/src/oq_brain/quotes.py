"""Quote gate for versioned summaries and dossiers.

Public check (versioned text only): each literal quote (a quoted span or a `>` block) has at most MAX_WORDS words
and a locator (p. n, para. n, t=n or frame fNNN) in the same paragraph, and a file has at most MAX_QUOTES quotes.
Local check (only where brain/private/ holds the unit's extraction): no run of RUN_WORDS words of the summary
appears verbatim in the extracted text, which catches copying without quotation marks."""
from __future__ import annotations

import os
import re
from pathlib import Path

MAX_WORDS = 25
MAX_QUOTES = 3
RUN_WORDS = 12
# Deliberate shortcut: a quoted span under TERM_WORDS words is a term ("risk parity"), not a quote. A short literal
# phrase from a source therefore passes unlocated; if that matters, require a locator on every span instead.
TERM_WORDS = 4
LOCATOR = re.compile(r"\bp\. \d+|\bpara\. \d+|\bt=\d+|\bframe f\d+", re.IGNORECASE)
INLINE = re.compile(r'"([^"]+)"|“([^”]+)”')
CODE = re.compile(r"`[^`]*`")
MATH = re.compile(r"\$\$.*?\$\$|\$(?![\d\s])[^$\n]+?(?<!\s)\$", re.DOTALL)  # $x$, never "$5 and $10"
WORD = re.compile(r"\w+")


def _body_lines(text: str) -> list[tuple[int, str]]:
    """(line number, text) after the frontmatter, with fenced blocks and inline code blanked out."""
    lines = text.splitlines()
    start = lines.index("---", 1) + 1 if lines and lines[0] == "---" and "---" in lines[1:] else 0
    out, fence = [], False
    for n, line in enumerate(lines[start:], start + 1):
        if line.lstrip().startswith("```"):
            fence = not fence
            line = ""
        out.append((n, "" if fence else CODE.sub("", line)))
    return out


def _paragraphs(text: str) -> list[tuple[int, list[str]]]:
    paras, current, first = [], [], 0
    for n, line in _body_lines(text) + [(0, "")]:
        if line.strip():
            first = first or n
            current.append(line)
        elif current:
            paras.append((first, current))
            current, first = [], 0
    return paras


def _words(s: str) -> int:
    return len(LOCATOR.sub("", s).split())


def public_violations(text: str) -> list[str]:
    found = []  # (line, quote, paragraph)
    for first, lines in _paragraphs(text):
        para = "\n".join(lines)
        if all(line.lstrip().startswith(">") for line in lines):
            found.append((first, " ".join(line.lstrip()[1:] for line in lines), para))
            continue
        if para.lstrip().startswith("#"):  # a heading quotes a title, not the source text
            continue
        for m in INLINE.finditer(para):
            quote = m[1] or m[2]
            if _words(quote) >= TERM_WORDS:
                found.append((first + para.count("\n", 0, m.start()), quote, para))
    out = []
    for line, quote, para in found:
        if (n := _words(quote)) > MAX_WORDS:
            out.append(f"line {line}: quote has {n} words (max {MAX_WORDS})")
        if not LOCATOR.search(para):
            out.append(f"line {line}: quote without a locator (p. n, para. n, t=n or frame fNNN)")
    if len(found) > MAX_QUOTES:
        out.append(f"{len(found)} quotes (max {MAX_QUOTES})")
    return out


def copied_runs(summary: str, source: str) -> list[str]:
    """Each maximal run of RUN_WORDS or more summary words that appears verbatim (case and punctuation ignored)
    in the source. Headings and quotes are skipped: a title matches the title page, and a quote is literal by
    design, limited by public_violations."""
    prose = " ".join(INLINE.sub(" ", line) for _, line in _body_lines(summary)
                     if not line.lstrip().startswith(("#", ">")))  # titles and quotes have their own limits
    words = WORD.findall(MATH.sub(" ", prose).lower())  # a formula is notation, not prose
    src = WORD.findall(source.lower())
    grams = {tuple(src[i:i + RUN_WORDS]) for i in range(len(src) - RUN_WORDS + 1)}
    out, i = [], 0
    while i <= len(words) - RUN_WORDS:
        if tuple(words[i:i + RUN_WORDS]) not in grams:
            i += 1
            continue
        end = i + 1
        while end <= len(words) - RUN_WORDS and tuple(words[end:end + RUN_WORDS]) in grams:
            end += 1
        run = words[i:end + RUN_WORDS - 1]
        if sum(w.isalpha() and len(w) > 2 for w in run) * 2 >= len(run):  # numbers, dates or tickers are data
            out.append("copied from the source: " + " ".join(run))
        i = end + RUN_WORDS - 1
    return out


def check_file(path: Path, root: Path) -> list[str]:
    """Violations of one file, prefixed by its path relative to the repository `root`. A summary at
    brain/sources/<source>/summary/<unit>.md is also compared with its private text: brain/private/<source>/units/<unit>/
    (the exact input a source distilled) when it exists, else brain/private/<source>/extracted/<unit>/."""
    rel = Path(os.path.relpath(path, root))
    text = path.read_text()
    out = public_violations(text)
    parts = rel.parts
    if len(parts) == 5 and parts[:2] == ("brain", "sources") and parts[3] == "summary":
        private = root / "brain" / "private" / parts[2]
        extracted = private / "units" / rel.stem
        if not extracted.is_dir():
            extracted = private / "extracted" / rel.stem
        if extracted.is_dir():
            source = "\n".join(f.read_text(errors="replace") for f in sorted(extracted.rglob("*"))
                               if f.suffix in (".txt", ".md"))
            out += copied_runs(text, source)
    return [f"{rel.as_posix()}: {m}" for m in out]
