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


def remove_repeated_lines(units: list[dict], min_pages: int = 4, share: float = 0.5) -> list[dict]:
    """Drop short lines (headers/footers) that appear on most PDF pages.

    Also drops lines that are only a page number. Only used when the
    document has at least `min_pages` pages, so short docs are untouched.
    """
    if len(units) < min_pages:
        return units
    counts = Counter()
    for u in units:
        counts.update({line.strip() for line in u["text"].split("\n") if line.strip()})
    limit = share * len(units)
    repeated = {line for line, n in counts.items() if n >= limit and len(line) <= 100}
    cleaned = []
    for u in units:
        kept = [line for line in u["text"].split("\n")
                if line.strip() not in repeated and not PAGE_NUMBER_LINE.match(line)]
        cleaned.append({**u, "text": "\n".join(kept)})
    return cleaned
