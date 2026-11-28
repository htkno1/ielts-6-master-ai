"""Deterministic 'what to study next' recommender.

The recommender combines recent accuracy trends, recurring mistake categories,
overdue vocabulary reviews and declared profile weaknesses. Recurring weak
material outranks already-mastered material.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable

from .classifier import classify_mistake


SKILLS: tuple[str, ...] = (
    "reading",
    "listening",
    "writing",
    "speaking",
    "grammar",
    "vocabulary",
)

_ALIASES: dict[str, str] = {
    "read": "reading", "reading": "reading", "doc": "reading",
    "listen": "listening", "listening": "listening", "audio": "listening",
    "write": "writing", "writing": "writing", "essay": "writing",
    "speak": "speaking", "speaking": "speaking", "oral": "speaking",
    "gram": "grammar", "grammar": "grammar",
    "vocab": "vocabulary", "vocabulary": "vocabulary", "words": "vocabulary",
}

_LESSON_IDS: dict[str, str] = {
    "reading": "lesson_001",
    "listening": "lesson_002",
    "writing": "lesson_003",
    "speaking": "lesson_004",
    "grammar": "lesson_005",
    "vocabulary": "lesson_006",
}

_EXERCISE_IDS: dict[str, str] = {
    "reading": "read_001",
    "listening": "listen_001",
    "writing": "write_001",
    "speaking": "speak_001",
    "grammar": "gram_001",
    "vocabulary": "vocab_001",
}

_CATEGORY_SKILL: dict[str, str] = {
    "grammar": "grammar",
    "vocabulary": "vocabulary",
    "comprehension": "reading",
    "pronunciation": "speaking",
    "logical": "writing",
    "task_misunderstanding": "writing",
    "time_management": "listening",
}

_GRAMMAR_TOPICS: tuple[tuple[str, str, str], ...] = (
    ("tense", "gram_001", "Thì động từ và cách chia thì"),
    ("agreement", "gram_002", "Hòa hợp chủ vị"),
    ("article", "gram_003", "Mạo từ a/an/the"),
    ("preposition", "gram_004", "Giới từ"),
    ("relative", "gram_005", "Câu quan hệ"),
    ("conditional", "gram_006", "Câu điều kiện"),
    ("passive", "gram_007", "Câu bị động"),
    ("modal", "gram_008", "Động từ khuyết thiếu"),
    ("complex", "gram_009", "Câu phức"),
    ("linking", "gram_010", "Từ nối và kết nối ý"),
    ("comparative", "gram_011", "So sánh hơn/kém nhất"),
    ("sentence", "gram_012", "Cấu trúc câu"),
)


def _norm_skill(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    key = value.strip().lower()
    key = key.split("_")[0] if "_" in key else key
    return _ALIASES.get(key)


def _as_dicts(values: Any) -> list[dict[str, Any]]:
    if isinstance(values, dict):
        values = list(values.values())
    if not isinstance(values, (list, tuple)):
        return []
    return [item for item in values if isinstance(item, dict)]


def _ratio(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number > 1.0:
        number = number / 100.0
    return max(0.0, min(1.0, number))


def _attempt_accuracy(attempts: Any) -> dict[str, dict[str, float]]:
    """Weighted recent accuracy and trend per skill (later attempts count more)."""
    buckets: dict[str, list[float]] = {skill: [] for skill in SKILLS}
    for attempt in _as_dicts(attempts):
        skill = _norm_skill(
            attempt.get("skill")
            or attempt.get("section")
            or attempt.get("section_key")
            or attempt.get("category")
        )
        if not skill:
            continue
        value: float | None = None
        if "is_correct" in attempt:
            value = 1.0 if attempt["is_correct"] else 0.0
        elif "correct" in attempt and "total" in attempt:
            try:
                value = min(1.0, max(0.0, float(attempt["correct"]) / max(1, float(attempt["total"]))))
            except (TypeError, ValueError):
                value = None
        elif "score" in attempt and "total" in attempt:
            try:
                value = min(1.0, max(0.0, float(attempt["score"]) / max(1, float(attempt["total"]))))
            except (TypeError, ValueError):
                value = None
        elif "accuracy" in attempt:
            value = _ratio(attempt["accuracy"])
        if value is not None:
            buckets[skill].append(value)

    summary: dict[str, dict[str, float]] = {}
    for skill, values in buckets.items():
        if not values:
            continue
        weights = [float(i + 1) for i in range(len(values))]
        weighted = sum(v * w for v, w in zip(values, weights)) / sum(weights)
        trend = values[-1] - values[0] if len(values) > 1 else 0.0
        summary[skill] = {"accuracy": weighted, "trend": trend, "count": float(len(values))}
    return summary


def _mistake_recurrence(mistakes: Any) -> tuple[dict[str, int], dict[str, int]]:
    by_skill: dict[str, int] = {skill: 0 for skill in SKILLS}
    by_category: dict[str, int] = {}
    for mistake in _as_dicts(mistakes):
        raw_type = mistake.get("category") or mistake.get("type") or mistake.get("error_type") or ""
        category = str(raw_type).strip().lower()
        if category not in _CATEGORY_SKILL:
            category = classify_mistake(
                str(mistake.get("text") or mistake.get("original") or raw_type),
                str(mistake.get("context") or mistake.get("explanation_vi") or ""),
            )
        try:
            weight = max(1, int(mistake.get("count", 1)))
        except (TypeError, ValueError):
            weight = 1
        by_category[category] = by_category.get(category, 0) + weight
        skill = _norm_skill(mistake.get("skill"))
        target = skill or _CATEGORY_SKILL.get(category, "reading")
        by_skill[target] = by_skill.get(target, 0) + weight
    return by_skill, by_category


def _overdue_vocabulary(vocabulary: Any) -> tuple[dict[str, int], list[dict[str, Any]]]:
    by_skill: dict[str, int] = {skill: 0 for skill in SKILLS}
    overdue_items: list[dict[str, Any]] = []
    now = datetime.now(timezone.utc)
    for item in _as_dicts(vocabulary):
        due_raw = str(item.get("due_at") or "")
        is_overdue = False
        if due_raw:
            try:
                due = datetime.fromisoformat(due_raw.replace("Z", "+00:00"))
                if due.tzinfo is None:
                    due = due.replace(tzinfo=timezone.utc)
                is_overdue = due <= now
            except ValueError:
                is_overdue = False
        if not due_raw:
            try:
                is_overdue = int(item.get("interval_days") or 0) <= 0
            except (TypeError, ValueError):
                is_overdue = False
        if not is_overdue:
            continue
        skill = _norm_skill(item.get("skill")) or "vocabulary"
        by_skill[skill] = by_skill.get(skill, 0) + 1
        overdue_items.append(
            {
                "id": item.get("id", ""),
                "word": item.get("word") or item.get("term") or "",
                "due_at": due_raw or None,
                "reason_vi": "Đã quá hạn ôn; ưu tiên ôn lại bằng phương pháp lặp lại ngắt quãng.",
            }
        )
    return by_skill, overdue_items


def _declared_weaknesses(profile: Any) -> tuple[dict[str, int], list[dict[str, Any]]]:
    hits: dict[str, int] = {skill: 0 for skill in SKILLS}
    items: list[dict[str, Any]] = []
    if not isinstance(profile, dict):
        return hits, items
    raw = profile.get("weaknesses") or profile.get("weakness") or []
    if isinstance(raw, str):
        raw = [raw]
    for entry in _as_dicts(raw) if not isinstance(raw, str) else []:
        skill = _norm_skill(entry.get("skill") or entry.get("key") or entry.get("name"))
        label = str(entry.get("name") or entry.get("label") or entry.get("text") or "")
        skill = skill or _norm_skill(label)
        if not skill:
            category = classify_mistake(label, str(entry.get("reason_vi") or ""))
            skill = _CATEGORY_SKILL[category]
        hits[skill] += 1
        items.append({"skill": skill, "label": label or skill})
    if isinstance(raw, list):
        for entry in raw:
            if not isinstance(entry, str):
                continue
            skill = _norm_skill(entry) or _CATEGORY_SKILL.get(classify_mistake(entry))
            if skill:
                hits[skill] += 1
                items.append({"skill": skill, "label": entry})
    return hits, items


def _difficulty(accuracy: float, target_band: float) -> str:
    if accuracy >= 0.85 and target_band < 7.5:
        return "advanced"
    if accuracy >= 0.6:
        return "intermediate"
    return "foundation"


def recommend_next(
    *,
    profile: Any,
    attempts: Any,
    mistakes: Any,
    vocabulary: Any,
    target_band: float = 6.0,
) -> dict[str, Any]:
    """Recommend one next lesson/exercise with Vietnamese rationale.

    The function is fully deterministic apart from overdue date comparison.
    All inputs accept either lists of dicts or dicts keyed by id.
    """
    accuracy = _attempt_accuracy(attempts)
    recurrence, category_counts = _mistake_recurrence(mistakes)
    overdue_by_skill, overdue_items = _overdue_vocabulary(vocabulary)
    weakness_hits, weakness_items = _declared_weaknesses(profile)

    profile_accuracy: dict[str, float] = {}
    if isinstance(profile, dict):
        raw_accuracy = profile.get("skill_accuracy") or profile.get("accuracy_by_skill") or {}
        if isinstance(raw_accuracy, dict):
            for key, value in raw_accuracy.items():
                skill = _norm_skill(key)
                ratio = _ratio(value)
                if skill and ratio is not None:
                    profile_accuracy[skill] = ratio

    scores: dict[str, float] = {}
    for skill in SKILLS:
        stats = accuracy.get(skill)
        acc = stats["accuracy"] if stats else profile_accuracy.get(skill, 0.5)
        count = stats["count"] if stats else 0.0
        trend = stats["trend"] if stats else 0.0
        repeat = recurrence.get(skill, 0)
        overdue = overdue_by_skill.get(skill, 0)
        declared = weakness_hits.get(skill, 0)

        score = (
            (1.0 - acc) * 2.0
            + max(0.0, -trend) * 1.5
            + min(repeat, 8) * 0.35
            + min(overdue, 8) * 0.2
            + min(declared, 4) * 1.2
        )
        # A skill with strong accuracy and no recurring errors is mastered:
        # heavily discount it so revision never displaces active weaknesses.
        if acc >= 0.85 and count >= 2 and repeat == 0 and overdue == 0:
            score *= 0.25
        if count == 0 and repeat == 0 and overdue == 0 and declared == 0:
            score = 0.1 + SKILLS.index(skill) * 0.01
        scores[skill] = score

    chosen = SKILLS[0]
    for skill in SKILLS[1:]:
        if scores[skill] > scores[chosen]:
            chosen = skill

    stats = accuracy.get(chosen)
    acc = stats["accuracy"] if stats else profile_accuracy.get(chosen, 0.0)
    reasons: list[str] = []
    if stats:
        reasons.append(
            f"{chosen.title()} có độ chính xác gần đây {acc:.0%} qua {int(stats['count'])} lượt; "
            f"mục tiêu là band {target_band:.1f}."
        )
        if stats["trend"] < -0.03:
            reasons.append(f"Xu hướng gần đây giảm {abs(stats['trend']):.0%}, cần ưu tiên củng cố.")
    else:
        reasons.append(f"Chưa có dữ liệu độ chính xác cho {chosen}; ưu tiên theo thứ tự ổn định của hệ thống.")
    if recurrence.get(chosen, 0):
        relevant = [
            (name, count) for name, count in category_counts.items()
            if _CATEGORY_SKILL.get(name) == chosen or _norm_skill(name) == chosen
        ] or list(category_counts.items())
        top = sorted(relevant, key=lambda kv: (-kv[1], kv[0]))[:2]
        detail = ", ".join(f"{name} ({count} lần)" for name, count in top if count)
        reasons.append(f"Lỗi lặp lại liên quan đến {chosen}: {detail or 'nhiều lỗi tương tự'}.")
    if overdue_by_skill.get(chosen, 0):
        reasons.append(f"Có {overdue_by_skill[chosen]} mục từ vựng quá hạn cần ôn lại.")
    for entry in weakness_items:
        if entry["skill"] == chosen and len(reasons) < 5:
            reasons.append(f"Hồ sơ người học đánh giá {entry['label'] or chosen} là điểm yếu.")
    if not any(reasons):
        reasons.append(f"Chọn {chosen} dựa trên điểm ưu tiên cao nhất trong dữ liệu hiện có.")

    exercise_id = _EXERCISE_IDS[chosen]
    daily_targets = [
        f"Luyện 15 phút {chosen}: làm {exercise_id} và ghi lại 2 lỗi lặp lại.",
        "Ôn 5 từ vựng quá hạn bằng thẻ nhớ, tự đặt một câu cho mỗi từ.",
        "Viết 3 câu tự sửa lỗi đã gặp, đối chiếu với phần giải thích.",
    ]

    grammar_samples = " ".join(
        str(item.get("original") or item.get("text") or item.get("sentence") or "")
        for item in _as_dicts(mistakes)
    ).lower()
    grammar_revision: list[dict[str, str]] = []
    grammar_count = category_counts.get("grammar", 0)
    for keyword, gram_id, title in _GRAMMAR_TOPICS:
        if keyword in grammar_samples:
            grammar_revision.append(
                {
                    "id": gram_id,
                    "title_vi": title,
                    "reason_vi": f"Lỗi ngữ pháp liên quan xuất hiện {grammar_count} lần.",
                }
            )
        if len(grammar_revision) >= 3:
            break
    if not grammar_revision:
        reason = (
            f"Lỗi ngữ pháp xuất hiện {grammar_count} lần nhưng chưa rõ chủ đề cụ thể."
            if grammar_count
            else "Chưa có dữ liệu lỗi ngữ pháp cụ thể; đây là điểm khởi đầu an toàn."
        )
        grammar_revision = [
            {
                "id": "gram_001",
                "title_vi": "Ôn cơ bản thì và cấu trúc câu",
                "reason_vi": reason,
            }
        ]

    recommended_vocab = overdue_items[:5]
    if not recommended_vocab:
        for item in _as_dicts(vocabulary)[:5]:
            recommended_vocab.append(
                {
                    "id": item.get("id", ""),
                    "word": item.get("word") or item.get("term") or "",
                    "due_at": item.get("due_at"),
                    "reason_vi": "Chưa có lịch ôn quá hạn; xem lại để chuẩn bị cho bài tiếp theo.",
                }
            )

    return {
        "skill": chosen,
        "lesson_id": _LESSON_IDS[chosen],
        "exercise_id": exercise_id,
        "difficulty": _difficulty(acc, float(target_band)),
        "reasons": reasons,
        "vocabulary": recommended_vocab,
        "grammar_revision": grammar_revision,
        "daily_targets": daily_targets,
    }
