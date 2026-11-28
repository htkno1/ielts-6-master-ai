"""Dataset catalog loader and answer grading helpers."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..core.config import DATASET_DIR


@lru_cache(maxsize=64)
def load_json(relative_path: str) -> Any:
    path = DATASET_DIR / relative_path
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def collection(name: str) -> list[dict]:
    data = load_json(name)
    return data if isinstance(data, list) else []


def reading_exercises() -> list[dict]:
    return collection("reading/exercises.json")


def listening_exercises() -> list[dict]:
    return collection("listening/exercises.json")


def writing_prompts() -> list[dict]:
    return collection("writing/prompts.json")


def speaking_questions() -> list[dict]:
    return collection("speaking/questions.json")


def cue_cards() -> list[dict]:
    return collection("speaking/cue_cards.json")


def diagnostic_questions() -> list[dict]:
    return collection("diagnostic/questions.json")


def roadmap() -> list[dict]:
    return collection("roadmap/roadmap.json")


def exams() -> list[dict]:
    return collection("exams/exams.json")


def vocabulary() -> list[dict]:
    return collection("vocabulary/vocabulary.json")


def grammar_topics() -> list[dict]:
    return collection("grammar/grammar.json")


def question_strategies() -> list[dict]:
    """Per-question-type rules and solving steps (single source of truth)."""
    return collection("strategies/question_types.json")


def master_methods() -> list[dict]:
    """Consolidated skim / scan / locate / full-sentence method and quick reference."""
    return collection("strategies/master_methods.json")


def _type_key(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())


_STRATEGY_INDEX: dict[str, list[dict]] | None = None


def _strategy_index() -> dict[str, list[dict]]:
    global _STRATEGY_INDEX
    if _STRATEGY_INDEX is None:
        index: dict[str, list[dict]] = {}
        for entry in question_strategies():
            keys = {_type_key(entry.get("type"))}
            keys.update(_type_key(alias) for alias in entry.get("aliases", []))
            for key in keys:
                if not key:
                    continue
                index.setdefault(f"{_type_key(entry.get('skill'))}:{key}", []).append(entry)
                index.setdefault(key, []).append(entry)
        _STRATEGY_INDEX = index
    return _STRATEGY_INDEX


def strategy_for(skill: str | None, question_type: Any) -> dict | None:
    """Find the rule/method entry for a question type, preferring the given skill."""
    key = _type_key(question_type)
    if not key:
        return None
    index = _strategy_index()
    if skill:
        scoped = index.get(f"{_type_key(skill)}:{key}")
        if scoped:
            return scoped[0]
    matches = index.get(key)
    return matches[0] if matches else None


def public_strategy(strategy: dict | None) -> dict | None:
    if not strategy:
        return None
    return {
        "id": strategy.get("id"),
        "name_vi": strategy.get("name_vi"),
        "rule_vi": strategy.get("rule_vi"),
        "steps_vi": strategy.get("steps_vi", []),
        "traps_vi": strategy.get("traps_vi", []),
        "variants": strategy.get("variants", []),
    }


def by_id(items: list[dict], item_id: str) -> dict | None:
    found = next((item for item in items if item.get("id") == item_id), None)
    if found or not item_id:
        return found
    # Content packs use both "listen_001" and "lis_001" for listening exercises.
    if item_id.startswith("listen_"):
        alias = "lis_" + item_id[len("listen_") :]
        return next((item for item in items if item.get("id") == alias), None)
    if item_id.startswith("lis_"):
        alias = "listen_" + item_id[len("lis_") :]
        return next((item for item in items if item.get("id") == alias), None)
    return None


def public_question(question: dict, skill: str | None = None, container: dict | None = None) -> dict:
    allowed = ("id", "type", "prompt", "options", "audio_status", "note")
    result = {k: question[k] for k in allowed if k in question}
    strategy = public_strategy(strategy_for(skill, question.get("type")))
    if strategy:
        result["strategy"] = strategy
    location = locate_evidence(container, question, skill)
    if location:
        result["location"] = location
    return result


def public_exercise(exercise: dict, skill: str) -> dict:
    allowed = (
        "id",
        "title",
        "format",
        "section",
        "level",
        "difficulty",
        "audio_status",
        "audio_url",
        "transcript_available",
        "passage",
        "prompt",
        "data_description",
        "min_words",
        "instructions_vi",
        "bullet_points",
        "preparation_seconds",
        "speaking_seconds",
        "duration_minutes",
        "sections",
        "notes_vi",
    )
    result = {k: exercise[k] for k in allowed if k in exercise}
    if skill in {"listening", "reading"}:
        result["questions"] = [public_question(q, skill, exercise) for q in exercise.get("questions", [])]
    if skill == "reading":
        result["vocabulary"] = exercise.get("vocabulary", [])
    if skill == "listening":
        result["transcript_available"] = bool(exercise.get("transcript"))
    result.setdefault("audio_status", "not_available")
    return result


def normalize_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip()).casefold()


_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def _overlap(needle: str, haystack: str) -> float:
    words = {word for word in re.findall(r"[a-z0-9]+", needle) if len(word) >= 4}
    if not words:
        return 0.0
    found = set(re.findall(r"[a-z0-9]+", haystack))
    return len(words & found) / len(words)


def locate_evidence(container: dict | None, question: dict, skill: str | None) -> dict | None:
    """Find the paragraph/line and sentence holding a question's evidence.

    Uses only bundled text and the question's own evidence/keywords: it never invents
    a location and returns None when there is no usable source text or match.
    """
    if not container or skill not in {"reading", "listening"}:
        return None
    source = container.get("passage") if skill == "reading" else container.get("transcript")
    if not isinstance(source, str) or not source.strip():
        return None

    needle = normalize_text(question.get("evidence"))
    if skill == "listening" and not needle:
        keywords = question.get("keywords") or []
        needle = normalize_text(" ".join(str(word) for word in keywords))

    if skill == "reading":
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", source) if part.strip()]
        best: tuple[float, int, int, str] | None = None
        for p_index, paragraph in enumerate(paragraphs, start=1):
            norm_para = normalize_text(paragraph)
            if needle and needle in norm_para:
                score = 1.0
            else:
                score = _overlap(needle, norm_para)
            if score <= 0:
                continue
            sentences = [part.strip() for part in _SENTENCE_SPLIT.split(paragraph) if part.strip()]
            for s_index, sentence in enumerate(sentences, start=1):
                local = _overlap(needle, normalize_text(sentence)) if needle else 0.0
                if needle and needle in normalize_text(sentence):
                    local = 1.0
                combined = 0.6 * local + 0.4 * score
                if local >= 0.3 and (best is None or combined > best[0]):
                    best = (combined, p_index, s_index, sentence)
        if not best or best[0] < 0.35:
            return None
        _, p_index, s_index, sentence = best
        return {
            "paragraph": p_index,
            "sentence": s_index,
            "text": sentence[:300],
            "label_vi": f"Đoạn {p_index}, câu {s_index}",
            "label_en": f"Paragraph {p_index}, sentence {s_index}",
        }

    lines = [line.strip() for line in source.splitlines() if line.strip()]
    keywords = [normalize_text(word) for word in (question.get("keywords") or []) if normalize_text(word)]
    best_line: tuple[int, int, str] | None = None
    for index, line in enumerate(lines, start=1):
        norm_line = normalize_text(line)
        score = 2 if needle and needle in norm_line else sum(1 for word in keywords if word in norm_line)
        if score and (best_line is None or score > best_line[0]):
            best_line = (score, index, line)
    if not best_line:
        return None
    _, index, line = best_line
    return {
        "line": index,
        "text": line[:300],
        "label_vi": f"Dòng {index} trong transcript",
        "label_en": f"Transcript line {index}",
    }


def normalized_answer(value: Any, options: list) -> str:
    """Map an submitted answer (text, index or label) onto the answer key text."""
    if isinstance(value, int) and not isinstance(value, bool):
        if 0 <= value < len(options):
            return normalize_text(options[value])
        return normalize_text(str(value))
    if isinstance(value, list):
        return "|".join(sorted(normalize_text(v) for v in value))
    text = normalize_text(value)
    if len(text) == 1 and text.isalpha():
        index = ord(text) - ord("a")
        if 0 <= index < len(options):
            return normalize_text(options[index])
    return text


def grade_questions(
    questions: list[dict],
    answers: dict[str, Any],
    skill: str | None = None,
    container: dict | None = None,
) -> tuple[int, list[dict], list[dict]]:
    """Return (score, per_question details, mistake payloads)."""
    details: list[dict] = []
    mistakes: list[dict] = []
    score = 0
    for question in questions:
        qid = str(question.get("id", ""))
        expected = question.get("answer")
        method = public_strategy(strategy_for(skill, question.get("type")))
        location = locate_evidence(container, question, skill)
        if expected is None:
            details.append(
                {
                    "id": qid,
                    "type": question.get("type"),
                    "correct": None,
                    "manual_review": True,
                    "given": answers.get(qid),
                    "answer": None,
                    "explanation": "Manually reviewed section: no objective answer key.",
                    "strategy": method,
                    "location": location,
                }
            )
            continue
        given = answers.get(qid)
        correct = given is not None and normalize_text(expected) == normalized_answer(given, question.get("options", []))
        if correct:
            score += 1
        else:
            mistakes.append(
                {
                    "question_id": qid,
                    "prompt": question.get("prompt", ""),
                    "given": given,
                    "answer": expected,
                    "explanation": question.get("explanation_vi", question.get("evidence", "")),
                    "strategy": method,
                    "location": location,
                }
            )
        details.append(
            {
                "id": qid,
                "type": question.get("type"),
                "correct": correct,
                "given": given,
                "answer": expected,
                "evidence": question.get("evidence"),
                "explanation": question.get("explanation_vi", question.get("paraphrase", "")),
                "keywords": question.get("keywords", []),
                "distractors": question.get("distractors", []),
                "spelling_notes": question.get("spelling_notes", []),
                "strategy": method,
                "location": location,
            }
        )
    return score, details, mistakes
