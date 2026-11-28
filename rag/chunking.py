"""Paragraph-aware document chunking."""

from __future__ import annotations

import re
from typing import Any


def chunk_document(
    content: str, chunk_size: int = 800, overlap: int = 100
) -> list[dict[str, Any]]:
    """Split ``content`` into overlapping chunks.

    Paragraph boundaries are used first, then sentence boundaries, then word
    wrapping for unusually long blocks. ``chunk_index`` is zero-based.
    """
    try:
        size = max(1, int(chunk_size))
    except (TypeError, ValueError):
        size = 800
    try:
        ov = max(0, min(int(overlap), size - 1))
    except (TypeError, ValueError):
        ov = 0
    text = str(content or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return []

    units: list[str] = []
    for paragraph in re.split(r"\n\s*\n+", text):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if len(paragraph) <= size:
            units.append(paragraph)
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
            sentence = sentence.strip()
            if not sentence:
                continue
            if len(sentence) <= size:
                units.append(sentence)
                continue
            current = ""
            for word in sentence.split():
                if len(word) > size:
                    if current:
                        units.append(current)
                        current = ""
                    units.extend(word[i : i + size] for i in range(0, len(word), size))
                    continue
                if not current:
                    current = word
                elif len(current) + 1 + len(word) <= size:
                    current += " " + word
                else:
                    units.append(current)
                    current = word
            if current:
                units.append(current)

    raw_chunks: list[str] = []
    buffer = ""
    for unit in units:
        candidate = unit if not buffer else buffer + "\n\n" + unit
        if len(candidate) <= size:
            buffer = candidate
            continue
        if buffer:
            raw_chunks.append(buffer)
            buffer = ""
        if len(unit) <= size:
            buffer = unit
        else:  # defensive: units longer than size were already split above
            buffer = unit[:size]

    chunks: list[dict[str, Any]] = []
    previous = ""
    for index, raw in enumerate(raw_chunks):
        chunk = raw
        if previous and ov:
            tail = previous[-ov:]
            boundary = tail.find(" ")
            if 0 <= boundary < len(tail) - 1:
                tail = tail[boundary + 1 :]
            if tail and not chunk.startswith(tail):
                chunk = tail + "\n" + chunk
        chunk = chunk.strip()
        if chunk:
            chunks.append({"text": chunk, "chunk_index": index})
        previous = chunk
    return chunks
