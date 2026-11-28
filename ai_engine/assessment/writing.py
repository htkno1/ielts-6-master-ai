"""Evidence-based writing assessment with optional LLM refinement.

The deterministic baseline always runs. When the provider reports itself
available, a strict JSON review is requested and safely merged into the
baseline; a parse error or provider error leaves the baseline unchanged.
No output is presented as an official IELTS band.
"""

from __future__ import annotations

import json
import re
import statistics
from typing import Any

from .patterns import analyze_error_patterns


DISCLAIMER = (
    "AI-generated practice estimate only — not an official IELTS score or "
    "examiner judgement. Use it to guide revision, not as a verified result."
)

CRITERION_KEYS = (
    "task_achievement",
    "coherence_cohesion",
    "lexical_resource",
    "grammatical_range_accuracy",
)

_DISCOURSE_MARKERS = (
    "however", "therefore", "moreover", "furthermore", "in addition",
    "additionally", "consequently", "nevertheless", "on the other hand",
    "as a result", "for example", "for instance", "in conclusion", "overall",
    "firstly", "secondly", "finally", "whereas", "although", "despite",
    "in contrast", "similarly",
)

_MIN_WORDS = {
    "task2": 250,
    "task_1": 150,
    "task1": 150,
}

_ARTICLE_NOUNS = (
    "student", "teacher", "doctor", "engineer", "problem", "idea", "example",
    "person", "city", "country", "book", "car", "house", "child", "woman", "man",
)

_VERY_REPLACEMENTS = {
    "very good": "excellent",
    "very important": "crucial",
    "very big": "major",
    "very bad": "severe",
    "very small": "minor",
    "very difficult": "challenging",
    "very interesting": "engaging",
    "very useful": "valuable",
}

_JSON_SYSTEM = (
    "You are an IELTS writing practice reviewer. Return ONLY a valid JSON object. "
    "Allowed keys: criteria (object with task_achievement, coherence_cohesion, "
    "lexical_resource, grammatical_range_accuracy; each may contain rationale and "
    "band_range), strengths (array of strings), issues (array of objects with type, "
    "severity, original, suggestion, explanation_vi), corrected_sentences (array of "
    "objects with original, corrected, reason_vi), exercise (string), summary (string). "
    "Give actionable revision advice based on the learner's own text. Never claim an "
    "official IELTS score and never simply rewrite the whole essay."
)


def _words(text: str) -> list[str]:
    return re.findall(r"\b[\w']+\b", text or "", flags=re.UNICODE)


def _sentences(text: str) -> list[tuple[str, int, int]]:
    return [
        (match.group().strip(), match.start(), match.end())
        for match in re.finditer(r"[^.!?\n]+[.!?]?", text or "")
        if match.group().strip()
    ]


def _paragraphs(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"\n\s*\n+", (text or "").strip()) if part.strip()]


def _half(value: float) -> float:
    return round(max(0.5, min(9.0, float(value))) * 2) / 2


def _band_range(center: float) -> list[float]:
    center = _half(center)
    low = max(0.5, center - 0.5)
    high = min(9.0, center + 0.5)
    if high <= low:
        high = min(9.0, low + 0.5)
    return [low, high]


def _sentence_at(sentences: list[tuple[str, int, int]], position: int) -> str:
    for sentence, start, end in sentences:
        if start <= position < end:
            return sentence
    return sentences[0][0] if sentences else ""


def _add_correction(
    corrections: list[dict[str, str]],
    seen: set[str],
    original_sentence: str,
    corrected_sentence: str,
    reason_vi: str,
) -> None:
    original_sentence = original_sentence.strip()
    corrected_sentence = corrected_sentence.strip()
    if not original_sentence or not corrected_sentence or original_sentence == corrected_sentence:
        return
    key = original_sentence.lower()
    if key in seen or len(corrections) >= 5:
        return
    seen.add(key)
    corrections.append(
        {
            "original": original_sentence[:400],
            "corrected": corrected_sentence[:400],
            "reason_vi": reason_vi,
        }
    )


def _detect_evidence(essay: str, words: list[str], sentences: list[tuple[str, int, int]]) -> dict[str, Any]:
    issues: list[dict[str, str]] = []
    corrections: list[dict[str, str]] = []
    seen_corrections: set[str] = set()
    seen_issues: set[str] = set()

    def add_issue(
        kind: str,
        severity: str,
        original: str,
        suggestion: str,
        explanation_vi: str,
    ) -> None:
        if kind in seen_issues:
            return
        seen_issues.add(kind)
        issues.append(
            {
                "type": kind,
                "severity": severity,
                "original": original[:200],
                "suggestion": suggestion[:250],
                "explanation_vi": explanation_vi,
            }
        )

    # Repetition of intensifiers.
    very_matches = list(re.finditer(r"\bvery\b", essay, flags=re.IGNORECASE))
    if len(very_matches) >= 2:
        add_issue(
            "very_repetition",
            "medium",
            "very",
            "Replace repeated 'very + adjective' with one precise adjective, e.g. 'very important' -> 'crucial'.",
            "Từ 'very' lặp nhiều lần làm bài viết thiếu cụ thể; hãy dùng tính từ chính xác hơn.",
        )
        for match in very_matches[:5]:
            sentence = _sentence_at(sentences, match.start())
            replaced = sentence
            for phrase, replacement in _VERY_REPLACEMENTS.items():
                # Only rewrite when the intensifier follows a form of 'be';
                # otherwise the sentence has a separate error we should not mask.
                if re.search(
                    rf"\b(?:am|is|are|was|were|be|been|being)\s+{re.escape(phrase)}",
                    sentence, flags=re.IGNORECASE,
                ):
                    replaced = re.sub(
                        re.escape(phrase), replacement, replaced, count=1, flags=re.IGNORECASE
                    )
                    break
            if replaced == sentence:
                continue
            _add_correction(
                corrections, seen_corrections, sentence, replaced,
                "Thay cụm 'very + tính từ' bằng một tính từ chính xác, tự nhiên hơn.",
            )

    # Repetition of first-person opinion framing.
    think_matches = list(re.finditer(r"\bI think\b", essay, flags=re.IGNORECASE))
    if len(think_matches) >= 2:
        add_issue(
            "i_think_repetition",
            "low",
            "I think",
            "Vary opinion phrases: 'In my view', 'Many people argue', 'It seems that'.",
            "Cụm 'I think' lặp lại; hãy đa dạng cách nêu quan điểm để bài tự nhiên hơn.",
        )
        for match in think_matches[:2]:
            sentence = _sentence_at(sentences, match.start())
            replaced = re.sub(r"\bI think\b", "In my view", sentence, count=1, flags=re.IGNORECASE)
            _add_correction(
                corrections, seen_corrections, sentence, replaced,
                "Đổi cụm nêu ý kiến lặp lại bằng một cách diễn đạt khác.",
            )

    # Common agreement error.
    people_is = list(re.finditer(r"\bpeople\s+is\b", essay, flags=re.IGNORECASE))
    if people_is:
        match = people_is[0]
        add_issue(
            "people_is",
            "high",
            match.group(0),
            "people are",
            "'People' là danh từ số nhiều, phải đi với 'are'.",
        )
        sentence = _sentence_at(sentences, match.start())
        replaced = re.sub(r"\bpeople\s+is\b", "people are", sentence, count=1, flags=re.IGNORECASE)
        _add_correction(corrections, seen_corrections, sentence, replaced, "Sửa lỗi hòa hợp chủ vị: people + are.")

    # Missing articles before common singular nouns.
    article_pattern = r"\b(is|are|was|were|be)\s+(" + "|".join(_ARTICLE_NOUNS) + r")\b"
    article_matches = list(re.finditer(article_pattern, essay, flags=re.IGNORECASE))
    if article_matches:
        match = article_matches[0]
        noun = match.group(2)
        add_issue(
            "article_missing",
            "medium",
            match.group(0),
            f"{match.group(1)} a {noun} (or 'the {noun}' if it is already known)",
            "Danh từ đếm được số thường cần mạo từ 'a/an' hoặc 'the' trước nó.",
        )
        for item in article_matches[:3]:
            sentence = _sentence_at(sentences, item.start())
            replaced = re.sub(
                article_pattern,
                lambda m: f"{m.group(1)} a {m.group(2)}",
                sentence,
                count=1,
                flags=re.IGNORECASE,
            )
            _add_correction(corrections, seen_corrections, sentence, replaced, "Thêm mạo từ trước danh từ đếm được số ít.")

    # Typography and mechanics.
    if re.search(r" {2,}", essay):
        add_issue(
            "double_space", "low", "  ", "Use a single space between words.",
            "Khoảng trắng thừa làm bài viết trông thiếu chỉn chu.",
        )
    if re.search(r"[.!?]\s+[a-z]", essay):
        match = re.search(r"[.!?]\s+([a-z])", essay)
        sentence = _sentence_at(sentences, match.start()) if match else ""
        add_issue(
            "capital_after_period", "medium", match.group(0) if match else ". a",
            "Capitalise the first word after a full stop.",
            "Chữ cái đầu câu sau dấu chấm phải viết hoa.",
        )
        if match and sentence:
            replaced = re.sub(r"([.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), sentence, count=1)
            _add_correction(corrections, seen_corrections, sentence, replaced, "Viết hoa chữ đầu câu sau dấu chấm.")

    repeated_word = re.search(r"\b(\w+)\s+\1\b", essay, flags=re.IGNORECASE)
    if repeated_word:
        add_issue(
            "repeated_word", "medium", repeated_word.group(0), repeated_word.group(1),
            "Từ bị lặp ngay liền nhau; hãy xóa từ thừa.",
        )
        sentence = _sentence_at(sentences, repeated_word.start())
        replaced = re.sub(r"\b(\w+)\s+\1\b", r"\1", sentence, count=1, flags=re.IGNORECASE)
        _add_correction(corrections, seen_corrections, sentence, replaced, "Xóa từ bị lặp liền nhau.")

    # Run-on sentences (mechanical length heuristic, not a grammar verdict).
    for sentence, _, _ in sentences:
        count = len(_words(sentence))
        if count > 32:
            add_issue(
                "run_on_sentence", "medium", sentence[:160] + ("..." if len(sentence) > 160 else ""),
                "Split into two shorter sentences, or link clauses with a suitable conjunction.",
                "Câu quá dài dễ gây hiểu nhầm; hãy tách ý hoặc dùng từ nối phù hợp.",
            )
            comma = sentence.rfind(",", 0, len(sentence) // 2 + 10)
            if comma > 25:
                head = sentence[:comma].strip()
                tail = sentence[comma + 1 :].strip()
                if tail:
                    replaced = head + ". " + tail[0].upper() + tail[1:]
                    _add_correction(corrections, seen_corrections, sentence, replaced, "Tách câu dài thành hai câu ngắn hơn.")
            break

    markers_found = [
        marker for marker in _DISCOURSE_MARKERS
        if re.search(rf"\b{re.escape(marker)}\b", essay, flags=re.IGNORECASE)
    ]
    if len(words) >= 140 and not markers_found:
        add_issue(
            "cohesion_devices", "medium", "(no discourse markers detected)",
            "Add accurate linkers such as 'however', 'as a result', 'in addition'.",
            "Bài chưa có từ nối rõ ràng; hãy dùng từ nối để thể hiện quan hệ giữa các ý.",
        )

    error_patterns = analyze_error_patterns(issues)
    return {
        "issues": issues,
        "corrections": corrections,
        "markers_found": markers_found,
        "error_patterns": error_patterns,
        "grammar_error_count": sum(
            1 for issue in issues
            if issue["type"] in {"people_is", "article_missing", "capital_after_period", "repeated_word", "run_on_sentence", "double_space"}
        ),
    }


def _build_paragraph_analysis(paragraphs: list[str], markers: list[str]) -> list[dict[str, Any]]:
    analysis: list[dict[str, Any]] = []
    for index, paragraph in enumerate(paragraphs, start=1):
        count = len(_words(paragraph))
        first = _sentences(paragraph)[0][0] if _sentences(paragraph) else paragraph[:140]
        if count < 30:
            comment = f"Đoạn {index} chỉ có {count} từ; ý chính có thể chưa được phát triển đủ."
            suggestion = "Thêm một giải thích hoặc ví dụ cụ thể cho ý chính của đoạn."
        elif count > 120:
            comment = f"Đoạn {index} có {count} từ, khá dài cho một ý chính."
            suggestion = "Cân nhắc tách thành hai đoạn nếu đoạn này chứa hơn một ý chính."
        else:
            comment = f"Đoạn {index} có {count} từ, độ dài phù hợp để phát triển một ý chính."
            suggestion = "Kiểm tra câu chủ đề và câu kết có liên hệ rõ với nhau."
        analysis.append(
            {
                "index": index,
                "word_count": count,
                "first_sentence": first[:180],
                "comment_vi": comment,
                "suggestion_vi": suggestion,
                "discourse_markers": [m for m in markers if re.search(rf"\b{re.escape(m)}\b", paragraph, re.IGNORECASE)],
            }
        )
    return analysis


def _build_exercise(issues: list[dict[str, str]], sentences: list[tuple[str, int, int]]) -> dict[str, Any]:
    focus = list(dict.fromkeys(issue["type"] for issue in issues))[:4]
    items: list[dict[str, str]] = []
    for issue in issues[:3]:
        sample = issue["original"]
        items.append(
            {
                "prompt_vi": f"Sửa lỗi sau trong bài của bạn: “{sample}”",
                "answer": issue["suggestion"],
                "explanation_vi": issue["explanation_vi"],
            }
        )
    if not items and sentences:
        sample = sentences[0][0]
        items.append(
            {
                "prompt_vi": f"Mở rộng câu của bạn bằng một lý do và một ví dụ: “{sample}”",
                "answer": "Viết thêm 1 câu giải thích lý do và 1 câu đưa ví dụ cụ thể.",
                "explanation_vi": "Phát triển ý giúp đáp ứng yêu cầu độ dài và độ chi tiết của đề bài.",
            }
        )
    return {
        "title_vi": "Bài tập sửa lỗi từ chính bài viết của bạn",
        "instruction_vi": "Đọc từng câu, tự sửa trước khi xem đáp án gợi ý, sau đó viết lại câu đã sửa.",
        "focus": focus,
        "items": items,
    }


def _criteria_baseline(
    *, prompt: str, task_type: str, essay: str, words: list[str],
    paragraphs: list[str], sentences: list[tuple[str, int, int]], evidence: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    word_count = len(words)
    task_key = str(task_type or "").strip().lower()
    minimum = _MIN_WORDS.get(task_key, 250 if "2" in task_key else 150)
    ratio = word_count / max(1, minimum)
    prompt_words = {w.lower() for w in _words(prompt) if len(w) > 3}
    essay_words = {w.lower() for w in words}
    overlap = len(prompt_words & essay_words) / max(1, len(prompt_words))
    marker_count = len(evidence["markers_found"])
    ttr = len(essay_words) / max(1, word_count)
    lengths = [len(_words(sentence)) for sentence, _, _ in sentences]
    variety = statistics.pstdev(lengths) if len(lengths) > 1 else 0.0
    grammar_errors = evidence["grammar_error_count"]

    if ratio < 0.5:
        task_band = 4.0
    elif ratio < 0.8:
        task_band = 5.0
    elif ratio < 1.1:
        task_band = 6.0
    elif ratio < 1.5:
        task_band = 6.5
    else:
        task_band = 7.0
    if overlap >= 0.35:
        task_band += 0.5
    if len(paragraphs) >= 4:
        task_band += 0.5
    elif len(paragraphs) <= 1:
        task_band -= 0.5
    task_band -= min(1.0, 0.5 * sum(1 for i in evidence["issues"] if i["severity"] == "high"))

    cohesion_band = 5.0 + min(1.0, marker_count * 0.25) + (0.5 if variety > 6 else 0.0)
    cohesion_band += 0.5 if len(paragraphs) >= 4 else (-0.5 if len(paragraphs) < 2 else 0.0)
    if any(i["type"] == "cohesion_devices" for i in evidence["issues"]):
        cohesion_band -= 0.5

    lexical_band = 4.5 + ttr * 3.5
    if any(i["type"] == "very_repetition" for i in evidence["issues"]):
        lexical_band -= 0.5
    if any(i["type"] == "repeated_word" for i in evidence["issues"]):
        lexical_band -= 0.5
    if word_count >= 200:
        lexical_band += 0.5

    grammar_band = 7.0 - min(2.0, grammar_errors * 0.5)
    if variety > 6:
        grammar_band += 0.5
    if word_count < 100:
        grammar_band -= 0.5

    marker_example = ", ".join(evidence["markers_found"][:4]) or "none detected"
    criteria = {
        "task_achievement": {
            "band_range": _band_range(task_band),
            "rationale": (
                f"Evidence: {word_count} words against a typical {minimum}-word minimum "
                f"({ratio:.0%} of target), {len(paragraphs)} paragraph(s), and "
                f"{overlap:.0%} overlap with prompt content words. "
                "Band range reflects length and coverage only."
            ),
        },
        "coherence_cohesion": {
            "band_range": _band_range(cohesion_band),
            "rationale": (
                f"Evidence: {len(paragraphs)} paragraph(s), {marker_count} distinct discourse "
                f"markers ({marker_example}), sentence-length standard deviation {variety:.1f} words."
            ),
        },
        "lexical_resource": {
            "band_range": _band_range(lexical_band),
            "rationale": (
                f"Evidence: type-token ratio {ttr:.2f} across {word_count} words; "
                f"{len(essay_words)} distinct words; "
                f"{sum(1 for i in evidence['issues'] if i['type'] == 'very_repetition')} repeated-intensifier pattern(s)."
            ),
        },
        "grammatical_range_accuracy": {
            "band_range": _band_range(grammar_band),
            "rationale": (
                f"Evidence: {grammar_errors} flagged mechanical/agreement pattern(s), "
                f"{len(sentences)} sentence(s), sentence-length variation {variety:.1f} words."
            ),
        },
    }
    strengths: list[str] = []
    if word_count >= minimum:
        strengths.append(f"You reached the typical minimum length ({word_count} words).")
    if len(paragraphs) >= 3:
        strengths.append(f"The answer is organised into {len(paragraphs)} paragraphs.")
    if marker_count >= 2:
        strengths.append(f"You used {marker_count} different linking devices ({marker_example}).")
    if ttr >= 0.55 and word_count >= 100:
        strengths.append(f"Lexical variety is reasonable for a practice draft (TTR {ttr:.2f}).")
    if not strengths:
        strengths.append("A written response was supplied, so specific revision targets can be identified.")
    return criteria, strengths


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


def _mean_band(criteria: dict[str, dict[str, Any]]) -> list[float]:
    centers = [(item["band_range"][0] + item["band_range"][1]) / 2 for item in criteria.values()]
    center = _half(sum(centers) / len(centers))
    return _band_range(center)


def _merge_llm(payload: dict[str, Any], baseline: dict[str, Any]) -> None:
    """Merge only well-formed LLM fields; baseline evidence always wins."""
    llm_criteria = payload.get("criteria")
    if isinstance(llm_criteria, dict):
        for key in CRITERION_KEYS:
            entry = llm_criteria.get(key)
            if not isinstance(entry, dict):
                continue
            rationale = entry.get("rationale")
            if isinstance(rationale, str) and 10 <= len(rationale) <= 400:
                baseline["criteria"][key]["rationale"] += " AI review: " + rationale.strip()
            band = entry.get("band_range")
            if isinstance(band, (list, tuple)) and len(band) == 2:
                try:
                    suggestion = _half((float(band[0]) + float(band[1])) / 2)
                except (TypeError, ValueError):
                    suggestion = None
                if suggestion is not None:
                    current_range = baseline["criteria"][key]["band_range"]
                    current = (current_range[0] + current_range[1]) / 2
                    adjusted = _half(current + max(-0.5, min(0.5, suggestion - current)) / 2)
                    baseline["criteria"][key]["band_range"] = _band_range(adjusted)

    strengths = payload.get("strengths")
    if isinstance(strengths, list):
        for item in strengths[:3]:
            if isinstance(item, str) and item.strip() and item not in baseline["strengths"]:
                baseline["strengths"].append(item.strip()[:200])

    issues = payload.get("issues")
    if isinstance(issues, list):
        existing = {(i["type"], i["original"]) for i in baseline["issues"]}
        existing_originals = {i["original"].strip().lower() for i in baseline["issues"]}
        for item in issues[:3]:
            if not isinstance(item, dict):
                continue
            kind = str(item.get("type") or "ai_suggestion")[:60]
            original = str(item.get("original") or "")[:200]
            if (kind, original) in existing or original.strip().lower() in existing_originals:
                continue
            severity = str(item.get("severity") or "low")
            if severity not in {"high", "medium", "low"}:
                severity = "low"
            baseline["issues"].append(
                {
                    "type": kind,
                    "severity": severity,
                    "original": original,
                    "suggestion": str(item.get("suggestion") or "")[:250],
                    "explanation_vi": str(item.get("explanation_vi") or "")[:300],
                }
            )
            existing.add((kind, original))

    corrections = payload.get("corrected_sentences")
    if isinstance(corrections, list) and len(baseline["corrected_sentences"]) < 5:
        seen = {c["original"].lower() for c in baseline["corrected_sentences"]}
        for item in corrections:
            if len(baseline["corrected_sentences"]) >= 5 or not isinstance(item, dict):
                break
            original = str(item.get("original") or "")
            if not original or original.lower() in seen:
                continue
            baseline["corrected_sentences"].append(
                {
                    "original": original[:400],
                    "corrected": str(item.get("corrected") or "")[:400],
                    "reason_vi": str(item.get("reason_vi") or "Xem lại câu này.")[:300],
                }
            )
            seen.add(original.lower())

    exercise = payload.get("exercise")
    if isinstance(exercise, str) and exercise.strip():
        baseline["exercise"]["ai_hint_vi"] = exercise.strip()[:400]
    baseline["estimated_band_range"] = _mean_band(baseline["criteria"])


def assess_writing(
    *, prompt: str, task_type: str, essay: str, provider: Any
) -> dict[str, Any]:
    """Assess an IELTS-style writing response.

    Returns the keys required by ``docs/CONTRACT.md``: criteria,
    estimated_band_range, strengths, issues, corrected_sentences,
    paragraph_analysis, exercise, disclaimer and provider.
    """
    essay = str(essay or "")
    words = _words(essay)
    sentences = _sentences(essay)
    paragraphs = _paragraphs(essay)
    evidence = _detect_evidence(essay, words, sentences)
    criteria, strengths = _criteria_baseline(
        prompt=str(prompt or ""), task_type=str(task_type or ""), essay=essay,
        words=words, paragraphs=paragraphs, sentences=sentences, evidence=evidence,
    )
    result: dict[str, Any] = {
        "criteria": criteria,
        "estimated_band_range": _mean_band(criteria),
        "strengths": strengths,
        "issues": evidence["issues"],
        "corrected_sentences": evidence["corrections"],
        "paragraph_analysis": _build_paragraph_analysis(paragraphs, evidence["markers_found"]),
        "exercise": _build_exercise(evidence["issues"], sentences),
        "disclaimer": DISCLAIMER,
        "provider": getattr(provider, "provider_name", None) or "unknown",
    }

    if provider is not None:
        try:
            available = provider.is_available()
        except Exception:
            available = False
        if available:
            user_prompt = (
                "WRITING_ASSESSMENT_JSON\n"
                f"TASK_TYPE: {task_type}\nPROMPT: {prompt}\nESSAY:\n{essay}\n\n"
                f"DETERMINISTIC_BASELINE (evidence already computed): {json.dumps(criteria, ensure_ascii=False)}\n"
                "Return strict JSON only. Ground each rationale in the essay text and give "
                "actionable revision advice, not a full rewrite."
            )
            try:
                raw = provider.complete(user_prompt, system=_JSON_SYSTEM, max_tokens=1500)
            except Exception:
                raw = None
            parsed = _parse_json(raw)
            if parsed is not None:
                _merge_llm(parsed, result)
    return result
