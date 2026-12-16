"""Clean extracted text without damaging technical content.

What we change: invisible characters, odd spaces, Windows line endings,
runs of blank lines, trailing spaces, and (for PDFs) header/footer lines
that repeat on most pages.
What we never change: words, letter case, punctuation, commands, paths,
error codes, numbers or negations ("not", "don't").
"""

import re
from collections import Counter

INVISIBLE = dict.fromkeys(map(ord, "­​‌‍﻿"), None)
# PDF ligatures break keyword search ("conﬁguration" != "configuration").
LIGATURES = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"}
ODD_SPACES = re.compile(r"[  -   　\t]")
MULTI_SPACE = re.compile(r" {2,}")
MANY_BLANK_LINES = re.compile(r"\n{3,}")
PAGE_NUMBER_LINE = re.compile(r"^\s*(page\s*)?\d{1,4}(\s*(/|of)\s*\d{1,4})?\s*$", re.I)


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.translate(INVISIBLE)
    for lig, plain in LIGATURES.items():
        text = text.replace(lig, plain)
    text = ODD_SPACES.sub(" ", text)
    lines = [MULTI_SPACE.sub(" ", line).rstrip() for line in text.split("\n")]
    text = "\n".join(lines)
    text = MANY_BLANK_LINES.sub("\n\n", text)
    return text.strip()


EDGE_LINES = 3  # how many lines at the top and bottom of a page count as header/footer


def _edge_indexes(lines: list[str], edge: int = EDGE_LINES) -> set[int]:
    """Positions of the first and last `edge` non-empty lines of a page."""
    filled = [i for i, line in enumerate(lines) if line.strip()]
    return set(filled[:edge]) | set(filled[-edge:])


def remove_repeated_lines(units: list[dict], min_pages: int = 4, share: float = 0.5) -> list[dict]:
    """Drop PDF headers/footers: short lines repeated at the TOP or BOTTOM of most pages.

    Safety rules, so real content is never removed:
    - only lines in the header/footer zone (first/last EDGE_LINES non-empty lines)
      are counted and removed; the same line in the middle of a page is kept,
      so repeated instructions ("Click OK", "Restart Thunderbird") survive;
    - the line must repeat at the edge of at least `share` of the pages;
    - page-number-only lines are removed only in the edge zone;
    - documents with fewer than `min_pages` pages are not touched.
    """
    if len(units) < min_pages:
        return units
    pages = [u["text"].split("\n") for u in units]
    edge_counts = Counter()
    for lines in pages:
        edge_counts.update({lines[i].strip() for i in _edge_indexes(lines)})
    limit = share * len(units)
    repeated = {line for line, n in edge_counts.items() if n >= limit and len(line) <= 100}

    cleaned = []
    for u, lines in zip(units, pages):
        edges = _edge_indexes(lines)
        kept = [line for i, line in enumerate(lines)
                if not (i in edges and (line.strip() in repeated or PAGE_NUMBER_LINE.match(line)))]
        cleaned.append({**u, "text": "\n".join(kept)})
    return cleaned
