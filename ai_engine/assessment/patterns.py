"""Recurring-error analysis shared by writing, speaking and progress views."""

from __future__ import annotations

from typing import Any

from ..adaptive.classifier import classify_mistake


_TYPE_HINTS: dict[str, str] = {
    "very_repetition": "vocabulary",
    "i_think_repetition": "vocabulary",
    "article_missing": "grammar",
    "people_is": "grammar",
    "double_space": "grammar",
    "capital_after_period": "grammar",
    "run_on_sentence": "grammar",
    "repeated_word": "grammar",
    "word_choice": "vocabulary",
    "filler_overuse": "pronunciation",
    "low_lexical_variety": "vocabulary",
    "short_answer": "comprehension",
    "memorization_risk": "task_misunderstanding",
}

_CATEGORY_VI: dict[str, str] = {
    "grammar": "ngữ pháp",
    "vocabulary": "từ vựng",
    "comprehension": "hiểu nội dung",
    "pronunciation": "phát âm",
    "logical": "liên kết ý",
    "task_misunderstanding": "hiểu sai yêu cầu đề",
    "time_management": "quản lý thời gian",
}

_EXAMPLE_KEYS = ("original", "sentence", "text", "excerpt", "mistake", "example", "quote")


def _category_of(mistake: dict[str, Any]) -> str:
    raw = str(
        mistake.get("category")
        or mistake.get("type")
        or mistake.get("error_type")
        or mistake.get("mistake_type")
        or ""
    ).strip().lower()
    if raw in _TYPE_HINTS:
        return _TYPE_HINTS[raw]
    if raw in _CATEGORY_VI:
        return raw
    return classify_mistake(
        str(mistake.get("text") or mistake.get("original") or ""),
        f"{raw} {mistake.get('context') or mistake.get('explanation_vi') or ''}",
    )


def _example_of(mistake: dict[str, Any]) -> str:
    for key in _EXAMPLE_KEYS:
        value = mistake.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()[:240]
    for key in ("explanation_vi", "reason_vi", "note", "feedback"):
        value = mistake.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()[:240]
    return "(không có trích dẫn gốc)"


def analyze_error_patterns(mistakes: list[dict]) -> list[dict]:
    """Group mistakes by category with counts, examples and Vietnamese priority.

    The input items may use ``category``, ``type``, ``error_type`` or free text;
    unknown types are classified by :func:`classify_mistake`. Results are sorted
    by descending frequency, then by category name for stable output.
    """
    groups: dict[str, dict[str, Any]] = {}
    for mistake in mistakes or []:
        if not isinstance(mistake, dict):
            continue
        category = _category_of(mistake)
        group = groups.setdefault(category, {"count": 0, "examples": []})
        try:
            weight = max(1, int(mistake.get("count", 1)))
        except (TypeError, ValueError):
            weight = 1
        group["count"] += weight
        example = _example_of(mistake)
        if example not in group["examples"] and len(group["examples"]) < 3:
            group["examples"].append(example)

    results: list[dict[str, Any]] = []
    for category, group in groups.items():
        count = int(group["count"])
        label_vi = _CATEGORY_VI.get(category, category)
        if count >= 3:
            priority = f"Ưu tiên cao: lỗi {label_vi} lặp {count} lần, cần sửa trước."
        elif count == 2:
            priority = f"Ưu tiên trung bình: lỗi {label_vi} xuất hiện 2 lần."
        else:
            priority = f"Ưu tiên thấp: theo dõi lỗi {label_vi} khi ôn tập."
        results.append(
            {
                "type": category,
                "count": count,
                "examples": group["examples"],
                "priority_vi": priority,
            }
        )
    results.sort(key=lambda item: (-item["count"], item["type"]))
    return results
