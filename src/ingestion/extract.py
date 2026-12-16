"""Extract text from source documents, keeping a locator for each piece.

Each extractor returns a list of "units": {"section": str|None, "page": int|None, "text": str}.
- PDF  -> one unit per page (page = 1-based page number, section = None)
- HTML -> one unit per heading section (section = heading text, page = None)
- RST/TXT -> one unit per heading section (page = None)
"""

import re
from pathlib import Path

from bs4 import BeautifulSoup
from pypdf import PdfReader


class ExtractionError(Exception):
    """Raised when a document cannot be read or has no extractable text."""


# ---------- PDF ----------

def extract_pdf(path: Path) -> list[dict]:
    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            raise ExtractionError("PDF is encrypted")
        units = []
        for number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            units.append({"section": None, "page": number, "text": text})
    except ExtractionError:
        raise
    except Exception as exc:  # pypdf raises many error types for broken files
        raise ExtractionError(f"cannot read PDF: {type(exc).__name__}: {exc}") from exc
    if not any(u["text"].strip() for u in units):
        raise ExtractionError("no extractable text (scanned or image-only PDF?)")
    return units


# ---------- HTML ----------

BOILERPLATE_TAGS = ["script", "style", "noscript", "nav", "header", "footer",
                    "aside", "form", "button", "svg", "iframe"]
HEADINGS = ["h1", "h2", "h3", "h4"]
BLOCKS = ["p", "li", "pre", "td", "th", "dt", "dd", "blockquote"]


def extract_html(path: Path) -> list[dict]:
    soup = BeautifulSoup(path.read_bytes(), "html.parser")
    for tag in soup(BOILERPLATE_TAGS):
        tag.decompose()
    # Prefer the main article content when the page has one.
    root = soup.find("article") or soup.find("main") or soup.body or soup
    page_title = soup.title.get_text(" ", strip=True) if soup.title else None

    units, section, parts = [], page_title, []

    def flush():
        text = "\n".join(p for p in parts if p)
        if (section or "").strip().lower() in {"table of contents", "contents"}:
            return  # a list of links to other sections adds no new content
        if text.strip():
            units.append({"section": section, "page": None, "text": text})

    for el in root.find_all(HEADINGS + BLOCKS):
        if el.name in HEADINGS:
            flush()
            section, parts = el.get_text(" ", strip=True) or section, []
        elif not el.find_parent(BLOCKS):  # skip blocks nested in blocks (no duplicates)
            # <pre> keeps its line breaks so commands stay intact.
            if el.name == "pre":
                text = el.get_text().replace("\r\n", "\n").replace("\r", "\n")
            else:
                text = el.get_text(" ", strip=True)
            if el.name == "li":
                text = "- " + text
            parts.append(text)
    flush()

    if not units:  # page without the usual block tags: fall back to all text
        text = root.get_text("\n", strip=True)
        if text:
            units.append({"section": page_title, "page": None, "text": text})
    if not units:
        raise ExtractionError("no extractable text in HTML")
    return units


# ---------- RST / TXT ----------

RST_UNDERLINE = re.compile(r"^([=\-~^\"'`#*+])\1{2,}\s*$")
MD_HEADING = re.compile(r"^#{1,4}\s+(.+)$")


def extract_text(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    units, section, buf = [], None, []

    def flush():
        text = "\n".join(buf).strip()
        if text:
            units.append({"section": section, "page": None, "text": text})

    i = 0
    while i < len(lines):
        line = lines[i]
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        md = MD_HEADING.match(line)
        if line.strip() and RST_UNDERLINE.match(nxt) and len(nxt.strip()) >= len(line.strip()):
            flush()
            section, buf = line.strip(), []
            i += 2
            continue
        if md:
            flush()
            section, buf = md.group(1).strip(), []
        elif not RST_UNDERLINE.match(line):  # drop over/underline decoration lines
            buf.append(line)
        i += 1
    flush()
    if not units:
        raise ExtractionError("empty text document")
    return units


EXTRACTORS = {"pdf": extract_pdf, "html": extract_html, "rst": extract_text, "txt": extract_text}


def extract(path: Path, fmt: str) -> list[dict]:
    """Extract units from a document of the given contract format."""
    if fmt not in EXTRACTORS:
        raise ExtractionError(f"unsupported format '{fmt}'")
    return EXTRACTORS[fmt](Path(path))
