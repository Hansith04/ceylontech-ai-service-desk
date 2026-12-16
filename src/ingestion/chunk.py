"""Split cleaned units into overlapping chunks with stable IDs.

Each unit (a PDF page or an HTML/RST section) is chunked on its own, so a
chunk never mixes two pages or two sections and keeps one locator.
"""

CHUNK_SIZE = 1500     # target characters per chunk
CHUNK_OVERLAP = 200   # characters repeated from the end of the previous chunk
MIN_CHUNK_CHARS = 30  # tiny leftovers (e.g. a lone page number) are dropped


def _break_point(text: str, start: int, end: int) -> int:
    """Best place to end a chunk: paragraph, line, sentence, then word boundary."""
    if end >= len(text):
        return len(text)
    floor = start + (end - start) // 2  # never cut a chunk below half size
    for sep in ("\n\n", "\n", ". ", " "):
        pos = text.rfind(sep, floor, end)
        if pos != -1:
            return pos + len(sep)
    return end  # one very long word: hard cut


def split_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    text = text.strip()
    if len(text) <= size:
        return [text] if text else []
    pieces, start = [], 0
    while start < len(text):
        end = _break_point(text, start, min(start + size, len(text)))
        piece = text[start:end].strip()
        if piece:
            pieces.append(piece)
        if end >= len(text):
            break
        # Step back by the overlap, then move forward to the next word start
        # so a chunk never begins in the middle of a word.
        nxt = max(end - overlap, start + 1)
        while nxt < end and not text[nxt - 1].isspace():
            nxt += 1
        start = nxt
    return pieces


def make_chunks(doc: dict, units: list[dict], source_sha256: str,
                size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[dict]:
    """Build contract chunk records for one document.

    chunk_id = <document_id>_CH0001, numbered in reading order. The same
    file and settings always give the same IDs (stable).
    """
    chunks, seen = [], set()
    for unit in units:
        for piece in split_text(unit["text"], size, overlap):
            if len(piece) < MIN_CHUNK_CHARS or piece in seen:
                continue  # skip tiny fragments and exact duplicates
            seen.add(piece)
            chunks.append({
                "chunk_id": f"{doc['document_id']}_CH{len(chunks) + 1:04d}",
                "document_id": doc["document_id"],
                "title": doc["title"],
                "source_url": doc["source_url"],
                "service": doc["service"],
                "format": doc["format"],
                "section": unit["section"],
                "page": unit["page"],
                "text": piece,
                "license_status": "approved",
                "source_sha256": source_sha256,
            })
    return chunks
