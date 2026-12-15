"""BM25 keyword search over chunks."""
import re
import unicodedata

from rank_bm25 import BM25Okapi

# One technical token: letters/digits/underscore, optionally joined by . - : / @
_TOKEN_RE = re.compile(r"[a-z0-9_]+(?:[.\-:/@][a-z0-9_]+)*")
_SPLIT_RE = re.compile(r"[.\-:/@_]")


def tokenize(text: str) -> list[str]:
    """Lowercase text into tokens, keeping technical identifiers whole.

    "smtp.example.com" -> ["smtp.example.com", "smtp", "example", "com"]
    "AUTH_FAILED"      -> ["auth_failed", "auth", "failed"]
    PDF ligatures are normalized first: "conﬁgured" -> ["configured"]
    """
    if not isinstance(text, str):
        return []
    tokens: list[str] = []
    normalized = unicodedata.normalize("NFKC", text).lower()
    for whole in _TOKEN_RE.findall(normalized):
        tokens.append(whole)
        parts = [p for p in _SPLIT_RE.split(whole) if p]
        if len(parts) > 1:
            tokens.extend(parts)
    return tokens


class BM25Index:
    """BM25 index over a list of chunk dicts (each has chunk_id and text)."""

    def __init__(self, chunks: list[dict]):
        self.chunks = list(chunks)
        corpus = [tokenize(c["text"]) for c in self.chunks]
        self._bm25 = BM25Okapi(corpus) if corpus else None

    def search(self, query: str, n: int = 20) -> list[tuple[str, float]]:
        """Return up to n (chunk_id, score) pairs, best first.

        Ties are broken by chunk_id so the order is always the same.
        Empty query or no matching words returns [].
        """
        tokens = tokenize(query)
        if not tokens or self._bm25 is None:
            return []
        scores = self._bm25.get_scores(tokens)
        order = sorted(
            range(len(scores)),
            key=lambda i: (-scores[i], self.chunks[i]["chunk_id"]),
        )
        return [
            (self.chunks[i]["chunk_id"], float(scores[i]))
            for i in order[:n]
            if scores[i] > 0
        ]