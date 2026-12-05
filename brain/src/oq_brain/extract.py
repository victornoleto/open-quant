"""PDF -> Markdown with a `[PAGE n]` marker before each page, so summaries can cite `p. n` and the checks can verify
it. n is the PDF page number (1-based), not the printed one.

Docling (layout, tables and formulas; GPU when available) is tried first, PyMuPDF second. Both live in the optional
extra `oq-brain[extract]`. Figures and table JSON are not kept: the summaries read the text, where Docling already
renders tables as Markdown.

Web pages go through `main_content` (lxml) and `html_to_markdown` (Docling); `normalize` gives the canonical text
that `text_sha256` hashes, which is how a sync tells a real change from a new visit."""
from __future__ import annotations

import hashlib
import html
import io
import json
import re
import unicodedata
from collections.abc import Callable, Iterable
from pathlib import Path

Pages = list[tuple[int, str]]


class ExtractError(RuntimeError):
    """No engine produced text for the PDF."""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def join_pages(pages: Iterable[tuple[int, str]]) -> str:
    return "\n".join(f"[PAGE {n}]\n{text.strip()}".rstrip() + "\n" for n, text in pages)


def _docling(pdf: Path) -> Pages:  # pragma: no cover  (needs the extract extra and a GPU; run by hand on real PDFs)
    from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption

    opts = PdfPipelineOptions(do_ocr=False, do_table_structure=True, do_formula_enrichment=True,
                              accelerator_options=AcceleratorOptions(device=AcceleratorDevice.AUTO))
    doc = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)}
                            ).convert(str(pdf)).document
    return [(n, html.unescape(doc.export_to_markdown(page_no=n))) for n in sorted(doc.pages)]  # Docling escapes &, <, >


def _pymupdf(pdf: Path) -> Pages:  # pragma: no cover  (needs the extract extra; run by hand on real PDFs)
    import pymupdf4llm

    chunks = pymupdf4llm.to_markdown(str(pdf), page_chunks=True, show_progress=False)
    return [(i, c["text"]) for i, c in enumerate(chunks, 1)]


ENGINES: list[tuple[str, Callable[[Path], Pages]]] = [("docling", _docling), ("pymupdf", _pymupdf)]


def extract(pdf: Path, out_dir: Path, *, engines: list[tuple[str, Callable[[Path], Pages]]] | None = None) -> dict:
    """Writes out_dir/content.md and out_dir/meta.json with the first engine that yields text; returns the meta.
    A failing engine is recorded in meta["fallbacks"]."""
    fallbacks = []
    for name, engine in ENGINES if engines is None else engines:
        try:
            pages = engine(pdf)
        except Exception as e:  # any engine failure moves on to the next engine; all of them are reported
            fallbacks.append(f"{name}: {e}")
            continue
        if not any(text.strip() for _, text in pages):
            fallbacks.append(f"{name}: no text (scanned PDF? OCR is off)")
            continue
        content = join_pages(pages)
        meta = {"source": pdf.name, "sha256": sha256(pdf), "engine": name, "pages": len(pages),
                "chars": len(content), "fallbacks": fallbacks}
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "content.md").write_text(content)
        (out_dir / "meta.json").write_text(json.dumps(meta, indent=1) + "\n")
        return meta
    raise ExtractError(f"{pdf.name}: " + "; ".join(fallbacks) + " (install oq-brain[extract] for the engines)")


def is_current(pdf: Path, out_dir: Path) -> bool:
    """True when out_dir holds an extraction of this exact PDF."""
    meta = out_dir / "meta.json"
    return meta.exists() and json.loads(meta.read_text()).get("sha256") == sha256(pdf)


# first selector that exists: post or page body (WordPress/Divi), main (HubSpot), main-content, body
CONTENT_XPATHS = ['//div[contains(concat(" ", @class, " "), " entry-content ")]', "//main",
                  '//div[@id="main-content"]', "//body"]
_converter = None


def main_content(page_html: str, title_suffix: str = "") -> tuple[str, str]:
    """(title without `title_suffix`, HTML of the main content only): menus, footers, related posts and scripts
    change without the text changing and must stay out of the hash. Needs lxml (extra `oq-brain[sync]`)."""
    import lxml.html

    doc = lxml.html.fromstring(page_html)
    title = (doc.findtext(".//title") or "").strip()
    title = title.split(title_suffix)[0].strip() if title_suffix else title
    for xp in CONTENT_XPATHS:
        found = doc.xpath(xp)
        if found:
            return title, lxml.html.tostring(found[0], encoding="unicode")
    return title, page_html


def html_to_markdown(page_html: str) -> str:  # pragma: no cover  (needs the extract extra; run by hand)
    global _converter
    from docling.datamodel.base_models import DocumentStream
    from docling.document_converter import DocumentConverter

    page_html = re.sub(r"<(script|style|noscript|form)\b.*?</\1>", "", page_html, flags=re.DOTALL | re.IGNORECASE)
    _converter = _converter or DocumentConverter()
    stream = DocumentStream(name="page.html", stream=io.BytesIO(f"<html><body>{page_html}</body></html>".encode()))
    return html.unescape(_converter.convert(stream).document.export_to_markdown())


def normalize(md: str) -> str:
    """Canonical form for the hash: NFC, no trailing spaces, at most one blank line in a row."""
    md = unicodedata.normalize("NFC", md).replace("\r\n", "\n")
    md = "\n".join(line.rstrip() for line in md.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"


def text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def page_document(title: str, url: str, kind: str, date: str | None, body: str, youtube: list[str]) -> str:
    """Local file of a web page: a header with its origin, `---`, then the body (the hash covers the body only)."""
    head = [f"# {title or url}", "", f"- Source: {url}", f"- Kind: {kind}"]
    if date:
        head.append(f"- Date: {date}")
    head += [f"- Video: https://www.youtube.com/watch?v={v}" for v in youtube]
    return "\n".join(head) + "\n\n---\n\n" + body
