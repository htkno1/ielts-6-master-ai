"""Keyword-based mistake classifier (English and Vietnamese)."""

from __future__ import annotations


# Ordered most-specific first; ties keep this order.
_KEYWORDS: dict[str, tuple[str, ...]] = {
    "task_misunderstanding": (
        "off topic", "off-topic", "task response", "misread", "wrong question", "did not answer",
        "wrong task", "task type", "essay structure", "answered a letter", "letter instead of essay",
        "lệch đề", "không trả lời", "hiểu sai đề", "đề bài", "yêu cầu của đề", "trả lời sai câu", "sai dạng bài",
    ),
    "time_management": (
        "time management", "timing", "ran out of time", "too slow", "deadline", "overtime",
        "quản lý thời gian", "hết giờ", "quá giờ", "chậm", "không kịp", "thời gian",
    ),
    "pronunciation": (
        "pronunciation", "intonation", "stress", "syllable", "speech sound", "ipa", "accent",
        "phát âm", "nhấn âm", "ngữ điệu", "âm tiết", "giọng",
    ),
    "grammar": (
        "grammar", "tense", "article", "preposition", "subject verb", "subject-verb", "agreement",
        "punctuation", "sentence structure", "relative clause", "conditional", "passive",
        "ngữ pháp", "mạo từ", "thì", "chia động từ", "giới từ", "hòa hợp", "cấu trúc câu", "dấu câu",
    ),
    "vocabulary": (
        "vocabulary", "word choice", "wrong word", "collocation", "synonym", "spelling", "register", "wording",
        "từ vựng", "từ", "diễn đạt", "đồng nghĩa", "chính tả", "cụm từ", "thuật ngữ",
    ),
    "logical": (
        "cohesion", "coherence", "linking", "transition", "logical", "structure of ideas",
        "conjunction", "liên kết", "mạch lạc", "kết nối", "logic", "từ nối", "liền mạch",
    ),
    "comprehension": (
        "comprehension", "understand", "main idea", "detail", "inference", "meaning", "reading",
        "listening", "hiểu", "ý chính", "đọc hiểu", "nghe hiểu", "suy luận", "nội dung",
    ),
}

_VALID = frozenset(_KEYWORDS)


def classify_mistake(text: str, context: str = "") -> str:
    """Map a mistake description to one of the seven supported categories.

    Keyword matches are counted in the combined ``text`` and ``context``; the
    best-scoring category wins. Ambiguous or unmatched input returns
    ``"comprehension"`` as the documented default.
    """
    combined = f"{text or ''} {context or ''}".lower()
    if not combined.strip():
        return "comprehension"
    best_category = "comprehension"
    best_score = 0
    for category, keywords in _KEYWORDS.items():
        score = sum(combined.count(keyword) for keyword in keywords)
        if score > best_score:
            best_category, best_score = category, score
    return best_category if best_score else "comprehension"


def supported_categories() -> tuple[str, ...]:
    """Return all valid category names (useful for callers/validation)."""
    return tuple(_VALID)
