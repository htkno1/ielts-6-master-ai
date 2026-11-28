"""Transcript-based speaking practice feedback (post-response only).

There is no audio analysis here: pronunciation is explicitly not assessed.
The improved answer is produced *after* the learner's response as a practice
reference, with an anti-memorisation note.
"""

from __future__ import annotations

import json
import re
import statistics
from typing import Any


DISCLAIMER = (
    "AI-generated practice estimate only — not an official IELTS score. "
    "Feedback is based on a transcript and optional speech-rate/filler data, "
    "not on verified examiner marking or audio analysis."
)

CRITERION_KEYS = (
    "fluency_coherence",
    "lexical_resource",
    "grammatical_range_accuracy",
    "pronunciation",
)

_PRONUNCIATION_RANGE = [0.5, 9.0]
_PRONUNCIATION_NOTE = (
    "Audio analysis was not performed. Pronunciation, stress and intonation were "
    "not evaluated; the full band range reflects the absence of evidence, not a "
    "measured pronunciation level."
)

_FILLER_PATTERN = re.compile(
    r"\b(?:um+|uh+|erm+|ah+|you know|i mean|basically|actually)\b",
    flags=re.IGNORECASE,
)

_PLAIN_WORDS = {
    "good": "beneficial",
    "bad": "harmful",
    "thing": "aspect",
    "things": "aspects",
    "kids": "children",
    "a lot of": "many",
    "very important": "crucial",
    "very good": "excellent",
    "get": "obtain",
    "stuff": "material",
}

_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "is", "are", "was", "were", "do", "does",
    "did", "you", "your", "i", "me", "my", "we", "our", "this", "that", "these",
    "those", "it", "its", "to", "of", "in", "on", "for", "with", "about", "have",
    "has", "had", "can", "could", "would", "should", "will", "like", "think",
    "really", "just", "there", "their", "they", "them", "what", "why", "how",
    "when", "where", "which", "who", "if", "from", "as", "at", "by", "so",
}

_ARTICLE_NOUNS = (
    "student", "teacher", "doctor", "engineer", "problem", "idea", "example",
    "person", "city", "country", "book", "car", "house", "child", "woman", "man",
)

_PART_MAX_WORDS = {1: 130, 2: 320, 3: 220}

_JSON_SYSTEM = (
    "You are an IELTS speaking practice reviewer working from a transcript only. "
    "Return ONLY valid JSON with keys: criteria (fluency_coherence, "
    "lexical_resource, grammatical_range_accuracy, pronunciation; each may have "
    "rationale), feedback (array of strings), vocabulary_suggestions (array of "
    "{original,suggestion,reason_vi}), grammar_corrections (array of "
    "{original,corrected,reason_vi}), improved_answer (string). Do not claim an "
    "official score. Do not assess pronunciation without audio. Give actionable "
    "advice tied to the learner's own words."
)


def _words(text: str) -> list[str]:
    return re.findall(r"\b[\w']+\b", text or "", flags=re.UNICODE)


def _half(value: float) -> float:
    return round(max(0.5, min(9.0, float(value))) * 2) / 2


def _band_range(center: float) -> list[float]:
    center = _half(center)
    low = max(0.5, center - 0.5)
    high = min(9.0, center + 0.5)
    if high <= low:
        high = min(9.0, low + 0.5)
    return [low, high]


def _normalise_fillers(filler_counts: Any) -> dict[str, int]:
    result: dict[str, int] = {}
    if isinstance(filler_counts, dict):
        pairs = list(filler_counts.items())
    elif isinstance(filler_counts, (list, tuple)):
        pairs = [
            (item.get("word") or item.get("filler"), item.get("count", 1))
            for item in filler_counts
            if isinstance(item, dict)
        ]
    else:
        pairs = []
    for key, value in pairs:
        name = str(key or "").strip().lower()
        if not name:
            continue
        try:
            count = max(0, int(float(value)))
        except (TypeError, ValueError):
            count = 0
        result[name] = result.get(name, 0) + count
    return result


def _fillers_from_transcript(transcript: str) -> dict[str, int]:
    result: dict[str, int] = {}
    for match in _FILLER_PATTERN.finditer(transcript or ""):
        key = match.group(0).lower()
        result[key] = result.get(key, 0) + 1
    return result


def _grammar_corrections(transcript: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    corrections: list[dict[str, str]] = []
    issues: list[dict[str, str]] = []
    seen: set[str] = set()

    def add(original: str, corrected: str, reason_vi: str, kind: str) -> None:
        if not original.strip() or original == corrected or original.lower() in seen:
            return
        if len(corrections) >= 5:
            return
        seen.add(original.lower())
        corrections.append(
            {"original": original[:300], "corrected": corrected[:300], "reason_vi": reason_vi}
        )
        issues.append(
            {
                "type": kind,
                "severity": "medium",
                "original": original[:200],
                "suggestion": corrected[:200],
                "explanation_vi": reason_vi,
            }
        )

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", transcript) if s.strip()]
    lowered = transcript.lower()
    if re.search(r"\bpeople\s+is\b", lowered):
        add("people is", "people are", "'People' là số nhiều, đi với 'are'.", "people_is")
    article_match = re.search(
        r"\b(is|are|was|were|be)\s+(" + "|".join(_ARTICLE_NOUNS) + r")\b",
        transcript, flags=re.IGNORECASE,
    )
    if article_match:
        add(
            article_match.group(0),
            f"{article_match.group(1)} a {article_match.group(2)}",
            "Danh từ đếm được số ít cần mạo từ phù hợp.",
            "article_missing",
        )
    very_match = re.search(r"\bvery\s+\w+", transcript, flags=re.IGNORECASE)
    if very_match:
        phrase = very_match.group(0)
        replacement = {
            "very important": "crucial", "very good": "excellent", "very big": "major",
            "very bad": "severe", "very difficult": "challenging",
        }.get(phrase.lower())
        if replacement:
            add(phrase, replacement, "Dùng tính từ chính xác hơn thay cho 'very + adjective'.", "very_repetition")
    repeated = re.search(r"\b(\w+)\s+\1\b", transcript, flags=re.IGNORECASE)
    if repeated:
        add(repeated.group(0), repeated.group(1), "Xóa từ bị lặp liền nhau.", "repeated_word")
    for sentence in sentences:
        if len(_words(sentence)) > 32:
            add(sentence, sentence[: len(sentence) // 2].rstrip(" ,") + ".", "Câu quá dài; hãy tách ý rõ ràng hơn.", "run_on_sentence")
            break
    return corrections, issues


def _vocabulary_suggestions(transcript: str, question: str) -> list[dict[str, str]]:
    suggestions: list[dict[str, str]] = []
    lowered = transcript.lower()
    for plain, better in _PLAIN_WORDS.items():
        if re.search(rf"\b{re.escape(plain)}\b", lowered):
            suggestions.append(
                {
                    "original": plain,
                    "suggestion": better,
                    "reason_vi": f"Thay '{plain}' bằng '{better}' để diễn đạt cụ thể và tự nhiên hơn.",
                }
            )
        if len(suggestions) >= 4:
            break
    if not suggestions:
        for word in _words(question):
            cleaned = word.strip("'").lower()
            if len(cleaned) > 4 and cleaned not in _STOPWORDS and cleaned not in lowered:
                suggestions.append(
                    {
                        "original": "(not used)",
                        "suggestion": cleaned,
                        "reason_vi": f"Bạn chưa dùng '{cleaned}' dù chủ đề câu hỏi gợi ý từ này.",
                    }
                )
            if len(suggestions) >= 3:
                break
    return suggestions


def _cleaned_answer(transcript: str, corrections: list[dict[str, str]] | None = None) -> str:
    text = _FILLER_PATTERN.sub("", transcript or "")
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    for correction in corrections or []:
        original = correction.get("original", "")
        replacement = correction.get("corrected", "")
        if original and replacement:
            text = re.sub(
                re.escape(original), replacement, text, count=1, flags=re.IGNORECASE
            )
    text = re.sub(r"\bis,\s+", "is ", text, flags=re.IGNORECASE)
    text = re.sub(r"([.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), text)
    if not text:
        return ""
    return text[0].upper() + text[1:]


def _parse_json(text: Any) -> dict[str, Any] | None:
    if not isinstance(text, str) or "[LLM_ERROR]" in text:
        return None
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        value = json.loads(cleaned[start : end + 1])
    except (ValueError, TypeError):
        return None
    return value if isinstance(value, dict) else None


def _mean_speaking_band(criteria: dict[str, dict[str, Any]]) -> list[float]:
    centers = [
        (criteria[key]["band_range"][0] + criteria[key]["band_range"][1]) / 2
        for key in ("fluency_coherence", "lexical_resource", "grammatical_range_accuracy")
    ]
    return _band_range(sum(centers) / len(centers))


def assess_speaking(
    *,
    part: Any,
    question: str,
    transcript: str,
    filler_counts: Any,
    words_per_minute: Any,
    provider: Any,
) -> dict[str, Any]:
    """Assess a speaking transcript produced in response to ``question``.

    Returns the keys required by ``docs/CONTRACT.md`` plus explicit confidence
    and memorisation-risk fields. ``improved_answer`` is a practice reference
    generated after the response and must not be memorised.
    """
    transcript = str(transcript or "")
    question = str(question or "")
    words = _words(transcript)
    word_count = len(words)
    fillers = _normalise_fillers(filler_counts)
    if not fillers:
        fillers = _fillers_from_transcript(transcript)
    filler_total = sum(fillers.values())
    filler_per_100 = 100.0 * filler_total / max(1, word_count)
    try:
        wpm = float(words_per_minute)
    except (TypeError, ValueError):
        wpm = 0.0
    unique = {w.lower() for w in words}
    ttr = len(unique) / max(1, word_count)
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", transcript) if s.strip()]
    lengths = [len(_words(sentence)) for sentence in sentences]
    variety = statistics.pstdev(lengths) if len(lengths) > 1 else 0.0
    corrections, grammar_issues = _grammar_corrections(transcript)
    suggestions = _vocabulary_suggestions(transcript, question)
    insufficient = word_count < 25

    try:
        part_number = int(part)
    except (TypeError, ValueError):
        part_number = 2
    max_expected = _PART_MAX_WORDS.get(part_number, 220)

    memorization_note = ""
    if word_count > max_expected or (
        word_count >= 140 and ttr >= 0.62 and filler_per_100 < 1.0 and variety < 4.0
    ):
        memorization_note = (
            "Memorisation risk: this answer is unusually long or polished relative to the "
            "fluency evidence (fillers, speech rate, repetition). Practise a spontaneous "
            "version; do not memorise model answers."
        )

    if insufficient:
        band_range = [0.5, 4.0]
        rationale = (
            "Insufficient speech evidence: only %d word(s) in the transcript. This wide "
            "range is a placeholder, not a band prediction." % word_count
        )
        criteria = {
            key: {"band_range": list(band_range), "rationale": rationale}
            for key in CRITERION_KEYS
        }
        confidence = "low"
    else:
        fluency = 6.0
        if wpm <= 0:
            fluency -= 0.5
        elif wpm < 90:
            fluency -= 1.0
        elif wpm < 120:
            fluency -= 0.5
        elif wpm <= 180:
            fluency += 0.5
        elif wpm > 220:
            fluency -= 0.5
        if filler_per_100 < 3:
            fluency += 0.5
        elif filler_per_100 > 12:
            fluency -= 1.0
        if variety > 5:
            fluency += 0.5
        if word_count < max_expected // 2:
            fluency -= 0.5

        lexical = 4.5 + ttr * 3.5
        if word_count >= 120:
            lexical += 0.5
        lexical -= min(1.0, len(suggestions) * 0.25)

        grammar = 7.0 - min(2.0, len(grammar_issues) * 0.5)
        if variety > 5:
            grammar += 0.5
        if len(sentences) < 2:
            grammar -= 0.5

        criteria = {
            "fluency_coherence": {
                "band_range": _band_range(fluency),
                "rationale": (
                    f"Evidence from transcript: {word_count} words, {wpm:.0f} words/minute "
                    f"(if supplied), {filler_total} filler(s) = {filler_per_100:.1f} per 100 words, "
                    f"sentence-length variation {variety:.1f} words. Pauses were not measured."
                ),
            },
            "lexical_resource": {
                "band_range": _band_range(lexical),
                "rationale": (
                    f"Evidence: type-token ratio {ttr:.2f} over {word_count} words, "
                    f"{len(unique)} distinct words, {len(suggestions)} word-choice upgrade(s) suggested."
                ),
            },
            "grammatical_range_accuracy": {
                "band_range": _band_range(grammar),
                "rationale": (
                    f"Evidence: {len(grammar_issues)} flagged pattern(s) in {len(sentences)} "
                    "sentence(s); only transcript-visible grammar was checked."
                ),
            },
            "pronunciation": {
                "band_range": list(_PRONUNCIATION_RANGE),
                "rationale": _PRONUNCIATION_NOTE,
            },
        }
        confidence = "medium" if wpm > 0 and word_count >= 60 else "low"

    feedback: list[str] = []
    if insufficient:
        feedback.append(
            "Insufficient speech evidence: the transcript is too short to judge fluency, "
            "vocabulary or grammar reliably. Please provide a fuller response."
        )
    else:
        feedback.append(
            f"Bạn nói {word_count} từ với tốc độ {f'{wpm:.0f} từ/phút' if wpm > 0 else 'không có dữ liệu tốc độ'}; "
            f"từ đệm xuất hiện {filler_total} lần ({filler_per_100:.1f}/100 từ)."
        )
        if filler_total:
            top = sorted(fillers.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
            feedback.append(
                "Filler words detected: "
                + ", ".join(f"'{name}' x{count}" for name, count in top)
                + ". Replace them with a brief pause and one clear idea."
            )
        else:
            feedback.append("No filler words were detected in the transcript; keep ideas connected naturally.")
        feedback.append(
            f"Lexical range: {len(unique)} distinct words in {word_count} words (TTR {ttr:.2f}). "
            "Mở rộng bằng cách nêu lý do và ví dụ thay vì lặp từ quen thuộc."
        )
        if grammar_issues:
            feedback.append(f"Có {len(grammar_issues)} mẫu lỗi ngữ pháp đáng sửa; xem phần grammar_corrections.")
        if word_count < max_expected // 2:
            feedback.append(f"Part {part_number} answers are usually longer than {word_count} words; develop one idea further.")
    if memorization_note:
        feedback.append(memorization_note)
    feedback.append("Practice note: this is transcript-only feedback and is not an official IELTS band.")

    cleaned = _cleaned_answer(transcript, corrections)
    improved_answer = (
        "Practice version (after your response — do not memorise): "
        + (cleaned[:1200] if cleaned else "Answer the question first, then compare your wording with a revised version.")
    )

    result: dict[str, Any] = {
        "criteria": criteria,
        "estimated_band_range": (
            [0.5, 4.0] if insufficient else _mean_speaking_band(criteria)
        ),
        "feedback": feedback,
        "improved_answer": improved_answer,
        "vocabulary_suggestions": suggestions,
        "grammar_corrections": corrections,
        "note_on_pronunciation": _PRONUNCIATION_NOTE,
        "disclaimer": DISCLAIMER,
        "provider": getattr(provider, "provider_name", None) or "unknown",
        "confidence": confidence,
        "metrics": {
            "word_count": word_count,
            "words_per_minute": wpm,
            "filler_counts": fillers,
            "filler_total": filler_total,
            "filler_per_100_words": round(filler_per_100, 2),
            "type_token_ratio": round(ttr, 3),
            "sentence_count": len(sentences),
        },
        "memorization_note": memorization_note,
        "error_patterns": [],
    }
    from .patterns import analyze_error_patterns  # local import avoids init cycle

    pattern_inputs = list(grammar_issues) + [
        {"type": "word_choice", **item} for item in suggestions
    ]
    result["error_patterns"] = analyze_error_patterns(pattern_inputs)

    if provider is not None:
        try:
            available = provider.is_available()
        except Exception:
            available = False
        if available:
            user_prompt = (
                "SPEAKING_ASSESSMENT_JSON\n"
                f"PART: {part_number}\nQUESTION: {question}\nTRANSCRIPT: {transcript}\n"
                f"FILLER_COUNTS: {json.dumps(fillers, ensure_ascii=False)}\n"
                f"WORDS_PER_MINUTE: {wpm}\n"
                "Return strict JSON only. Comment on the learner's own wording and give "
                "one concrete upgrade. Do not assess pronunciation without audio and do "
                "not claim an official score."
            )
            try:
                raw = provider.complete(user_prompt, system=_JSON_SYSTEM, max_tokens=1500)
            except Exception:
                raw = None
            parsed = _parse_json(raw)
            if parsed is not None:
                llm_criteria = parsed.get("criteria")
                if isinstance(llm_criteria, dict):
                    for key in CRITERION_KEYS:
                        entry = llm_criteria.get(key)
                        if not isinstance(entry, dict):
                            continue
                        rationale = entry.get("rationale")
                        if isinstance(rationale, str) and 10 <= len(rationale) <= 400:
                            criteria[key]["rationale"] += " AI review: " + rationale.strip()
                extra_feedback = parsed.get("feedback")
                if isinstance(extra_feedback, list):
                    for item in extra_feedback[:3]:
                        if isinstance(item, str) and item.strip() and item not in feedback:
                            feedback.append(item.strip()[:300])
                extra_vocab = parsed.get("vocabulary_suggestions")
                if isinstance(extra_vocab, list):
                    seen = {(s["original"], s["suggestion"]) for s in suggestions}
                    for item in extra_vocab[:3]:
                        if not isinstance(item, dict):
                            continue
                        pair = (str(item.get("original") or ""), str(item.get("suggestion") or ""))
                        if pair in seen or not pair[0]:
                            continue
                        suggestions.append(
                            {
                                "original": pair[0][:100],
                                "suggestion": pair[1][:100],
                                "reason_vi": str(item.get("reason_vi") or "Hãy cân nhắc từ này.")[:250],
                            }
                        )
                        seen.add(pair)
                extra_grammar = parsed.get("grammar_corrections")
                if isinstance(extra_grammar, list):
                    seen = {c["original"].lower() for c in corrections}
                    for item in extra_grammar[:3]:
                        if not isinstance(item, dict):
                            continue
                        original = str(item.get("original") or "")
                        if not original or original.lower() in seen or len(corrections) >= 5:
                            continue
                        corrections.append(
                            {
                                "original": original[:300],
                                "corrected": str(item.get("corrected") or "")[:300],
                                "reason_vi": str(item.get("reason_vi") or "Xem lại câu này.")[:250],
                            }
                        )
                        seen.add(original.lower())
                llm_improved = parsed.get("improved_answer")
                if isinstance(llm_improved, str) and llm_improved.strip():
                    polished = _cleaned_answer(llm_improved.strip(), corrections)
                    result["improved_answer"] = (
                        "Practice version (after your response — do not memorise): "
                        + (polished or llm_improved.strip())[:1200]
                    )
    return result
