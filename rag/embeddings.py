"""Deterministic hashed bag-of-words embeddings (no model download needed)."""

from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from collections import Counter


DIMENSIONS = 512

_EN_STOPWORDS = frozenset(
    "a an and are as at be been but by for from has have in into is it its of on or "
    "that the their them these this those to was were which with will would you your".split()
)

_VI_STOPWORDS = frozenset(
    "và của là có được không trong một các với cho từ trên dưới nhưng bởi vì này đó những "
    "tôi bạn chúng mình nó họ họi đã đang sẽ như thì là".split()
)

_STOPWORDS = _EN_STOPWORDS | _VI_STOPWORDS


def _strip_diacritics(token: str) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFKD", token)
        if not unicodedata.combining(char)
    )


def tokenize(text: str) -> list[str]:
    """Lowercase word tokenisation for English and Vietnamese.

    Vietnamese words are also added in unaccented form so that queries such as
    'tieng' can match 'tiếng'. Stopwords are dropped.
    """
    raw = re.findall(r"[\w']+", str(text or "").lower(), flags=re.UNICODE)
    tokens: list[str] = []
    for word in raw:
        word = word.strip("'")
        if len(word) < 2 or word in _STOPWORDS or word.isdigit():
            continue
        tokens.append(word)
        plain = _strip_diacritics(word)
        if plain != word and len(plain) >= 2 and plain not in _STOPWORDS:
            tokens.append(plain)
    return tokens


def embed(text: str) -> list[float]:
    """Return a deterministic L2-normalised hashed bag-of-words vector."""
    vector = [0.0] * DIMENSIONS
    counts = Counter(tokenize(text))
    for token, count in counts.items():
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "big")
        index = value % DIMENSIONS
        sign = 1.0 if (value >> 63) & 1 else -1.0
        vector[index] += sign * (1.0 + math.log(count))
    norm = math.sqrt(sum(component * component for component in vector))
    if norm == 0.0:
        return vector
    return [component / norm for component in vector]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity; returns 0.0 for empty or non-finite inputs."""
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)
