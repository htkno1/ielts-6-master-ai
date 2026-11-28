"""Initial diagnostic engine.

Every number here is an AI estimate from limited evidence, never an official IELTS result.
"""
from __future__ import annotations

import re
from typing import Any

from .catalog import diagnostic_questions, normalize_text, normalized_answer

DISCLAIMER = (
    "AI estimate only, based on limited practice evidence. This is NOT an official IELTS score, "
    "not a predicted guarantee, and not issued by an IELTS test provider. "
    "Listening questions in this diagnostic use written transcripts and cannot measure audio decoding. "
    "Pronunciation cannot be assessed without audio analysis. "
    "AI đánh giá dựa trên dữ liệu hạn chế, không phải điểm IELTS chính thức và không đảm bảo đạt Band 6.0."
)

SKILL_LABELS = {
    "listening": "Listening",
    "reading": "Reading",
    "writing": "Writing",
    "speaking": "Speaking",
    "grammar": "Grammar",
    "vocabulary": "Vocabulary",
    "fluency": "Fluency",
    "pronunciation": "Pronunciation",
}


def _clamp(value: float) -> float:
    return max(1.0, min(9.0, round(value * 2) / 2))


def _range_for_ratio(ratio: float, low: float = 2.5, high: float = 7.0) -> list[float]:
    value = low + (high - low) * max(0.0, min(1.0, ratio))
    mid = _clamp(value)
    return [max(1.0, mid - 0.5), min(9.0, mid + 0.5)]


def _text_metrics(text: str) -> dict[str, float]:
    words = re.findall(r"[A-Za-zÀ-ỹ']+", text or "")
    sentences = [s for s in re.split(r"[.!?]+", text or "") if s.strip()]
    unique = {w.casefold() for w in words}
    fillers = len(re.findall(r"\b(?:um+|uh+|like|you know|basically)\b", text or "", flags=re.I))
    return {
        "words": len(words),
        "sentences": max(1, len(sentences)),
        "avg_sentence_length": len(words) / max(1, len(sentences)),
        "type_token_ratio": len(unique) / max(1, len(words)),
        "fillers": fillers,
        "paragraphs": len([p for p in re.split(r"\n\s*\n", text or "") if p.strip()]),
    }


def _from_objectives(items: list[dict], answers: dict[str, Any]) -> tuple[list[float], str, int, int] | None:
    scored = [i for i in items if i.get("answer") is not None]
    if not scored:
        return None
    answered = 0
    correct = 0
    for item in scored:
        value = answers.get(item["id"])
        if value is None or (isinstance(value, str) and not value.strip()):
            continue
        answered += 1
        if normalize_text(item["answer"]) == normalized_answer(value, item.get("options", [])):
            correct += 1
    if answered == 0:
        return None
    ratio = correct / answered
    return _range_for_ratio(ratio), "medium" if answered >= 5 else "low", correct, answered


def build_diagnostic(answers_payload: list[dict], writing_text: str, speaking_transcript: str) -> dict:
    answers = {str(item.get("item_id")): item.get("value") for item in answers_payload}
    questions = diagnostic_questions()
    estimates: dict[str, dict] = {}
    evidence: dict[str, dict] = {}

    for skill, label in SKILL_LABELS.items():
        items = [q for q in questions if q.get("skill") == skill]
        result = _from_objectives(items, answers)
        if result:
            band_range, confidence, correct, answered = result
            estimates[skill] = {"estimated_range": band_range, "confidence": confidence, "basis": f"{correct}/{answered} objective items"}
            evidence[skill] = {"correct": correct, "answered": answered}
        elif skill in {"writing", "speaking", "fluency"}:
            text = writing_text if skill == "writing" else speaking_transcript
            if text and text.strip():
                metrics = _text_metrics(text)
                ratio = min(1.0, metrics["words"] / (180 if skill == "writing" else 120))
                ratio = 0.35 * ratio + 0.35 * min(1.0, metrics["type_token_ratio"] / 0.55) + 0.30 * min(
                    1.0, metrics["avg_sentence_length"] / (18 if skill == "writing" else 14)
                )
                if skill == "writing":
                    ratio += 0.08 * min(1.0, metrics["paragraphs"] / 4)
                estimates[skill] = {
                    "estimated_range": _range_for_ratio(ratio),
                    "confidence": "low",
                    "basis": "AI analysis of submitted text; no official marking",
                }
                evidence[skill] = metrics
        elif skill == "pronunciation":
            estimates[skill] = {
                "estimated_range": None,
                "confidence": "low",
                "basis": "Insufficient evidence: no audio analysis was performed in this diagnostic",
            }

    available = [v["estimated_range"] for v in estimates.values() if v.get("estimated_range")]
    if available:
        midpoints = [(r[0] + r[1]) / 2 for r in available]
        overall_mid = sum(midpoints) / len(midpoints)
        overall = [max(1.0, _clamp(overall_mid) - 0.5), min(9.0, _clamp(overall_mid) + 0.5)]
        confidence = "medium" if len(available) >= 5 else "low"
    else:
        overall = None
        confidence = "low"

    if overall and overall[1] < 4.5:
        estimated_level = "foundation (AI estimate, roughly below Band 4.5)"
    elif overall and overall[1] < 6.0:
        estimated_level = "intermediate (AI estimate, approaching Band 6.0)"
    elif overall:
        estimated_level = "upper-intermediate (AI estimate only)"
    else:
        estimated_level = "unestimated (insufficient evidence)"

    thresholds = {"listening": 6.0, "reading": 6.0, "writing": 6.0, "speaking": 6.0}
    strengths = [
        f"{SKILL_LABELS[skill]}: AI estimated range {estimates[skill]['estimated_range'][0]}-{estimates[skill]['estimated_range'][1]}"
        for skill, data in estimates.items()
        if data.get("estimated_range") and data["estimated_range"][1] >= thresholds.get(skill, 5.5)
    ]
    weaknesses = [
        f"{SKILL_LABELS[skill]}: AI estimated range {estimates[skill]['estimated_range'][0]}-{estimates[skill]['estimated_range'][1]}"
        for skill, data in estimates.items()
        if data.get("estimated_range") and data["estimated_range"][0] < 5.5
    ]
    if not strengths:
        strengths.append("No clear strength identified yet; continue collecting evidence through practice.")
    weaknesses.append("Pronunciation: no audio evidence in this diagnostic; complete a speaking recording for review.")

    error_patterns: list[dict] = []
    for item in questions:
        value = answers.get(item["id"])
        if value is None or item.get("answer") is None:
            continue
        if normalize_text(item["answer"]) != normalized_answer(value, item.get("options", [])):
            error_patterns.append(
                {
                    "skill": item.get("skill"),
                    "note": item.get("note", item.get("prompt", ""))[:200],
                    "type": item.get("error_type", "comprehension"),
                }
            )
    if writing_text:
        metrics = _text_metrics(writing_text)
        if metrics["paragraphs"] < 3:
            error_patterns.append({"skill": "writing", "type": "logical", "note": "Paragraphing is limited"})
    if speaking_transcript and _text_metrics(speaking_transcript)["fillers"] > 3:
        error_patterns.append({"skill": "speaking", "type": "fluency", "note": "Frequent filler words"})

    gaps = []
    for skill in ("listening", "reading", "writing", "speaking"):
        data = estimates.get(skill)
        if data and data.get("estimated_range"):
            gaps.append((6.0 - sum(data["estimated_range"]) / 2, skill))
        else:
            gaps.append((3.0, skill))
    gaps.sort(reverse=True)
    priorities = [
        {
            "skill": skill,
            "reason_vi": f"Kỹ năng {SKILL_LABELS[skill]} có khoảng cách lớn nhất tới mục tiêu Band 6.0 (ước tính).",
            "action_vi": f"Luyện {SKILL_LABELS[skill]} 30 phút/ngày, ôn lỗi sai và làm bài ngắn có phản hồi.",
        }
        for _, skill in gaps[:4]
    ]
    schedule = [
        {"day": "Monday", "focus": "Reading + Vocabulary", "minutes": 45, "note_vi": "Đọc passage ngắn, tra cứu paraphrase, ôn từ vựng quá hạn."},
        {"day": "Tuesday", "focus": "Listening", "minutes": 40, "note_vi": "Nghe (nếu có audio hợp pháp) hoặc học transcript và nhận diện keyword."},
        {"day": "Wednesday", "focus": "Writing Task 2", "minutes": 50, "note_vi": "Viết 1 đoạn/1 bài ngắn, đối chiếu 4 tiêu chí và sửa lỗi."},
        {"day": "Thursday", "focus": "Speaking", "minutes": 35, "note_vi": "Ghi âm Part 1/2, xem transcript, giảm filler words."},
        {"day": "Friday", "focus": "Grammar + Writing Task 1", "minutes": 45, "note_vi": "Ôn ngữ pháp lỗi lặp lại, viết mô tả dữ liệu."},
        {"day": "Saturday", "focus": "Mock practice + Review", "minutes": 60, "note_vi": "Làm bài có tính giờ, review sổ lỗi."},
        {"day": "Sunday", "focus": "Recovery + Spaced repetition", "minutes": 25, "note_vi": "Ôn từ vựng và lỗi sai theo lịch nhắc lại."},
    ]
    return {
        "estimates": estimates,
        "evidence": evidence,
        "overall_estimated_range": overall,
        "estimated_level": estimated_level,
        "confidence": confidence,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "error_patterns": error_patterns,
        "priorities": priorities,
        "schedule": schedule,
        "disclaimer": DISCLAIMER,
    }
