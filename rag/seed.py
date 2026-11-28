"""Original, paraphrased internal study notes (no official descriptor text)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


# The same clearly-labelled provenance string is used for every document.
_SOURCE = (
    "Original internal guide based on publicly described IELTS criteria "
    "(paraphrased; not official wording)"
)

_DISCLAIMER = (
    "\n\nStudy guide only: this is an internal paraphrase, not official IELTS "
    "wording, and it does not create or replace any official rule."
)


_STRATEGY_FILE = Path(__file__).resolve().parent.parent / "datasets" / "strategies" / "question_types.json"
_MASTER_FILE = Path(__file__).resolve().parent.parent / "datasets" / "strategies" / "master_methods.json"
_STRATEGY_LABELS = {"reading": "Reading", "listening": "Listening", "writing": "Writing", "speaking": "Speaking"}
_STRATEGY_NOTE = (
    "\n\nLưu ý: đây là cách giải gợi ý do hệ thống biên soạn để luyện tập, không phải quy định "
    "chính thức và không đảm bảo điểm số."
)


def strategy_documents() -> list[dict[str, Any]]:
    """One sourced guide per skill, generated from the shared strategy dataset."""
    try:
        with _STRATEGY_FILE.open(encoding="utf-8") as handle:
            entries = json.load(handle)
    except (OSError, ValueError):
        return []
    documents: list[dict[str, Any]] = []
    for skill, label in _STRATEGY_LABELS.items():
        skill_entries = [entry for entry in entries if entry.get("skill") == skill]
        if not skill_entries:
            continue
        blocks: list[str] = []
        for entry in skill_entries:
            lines = [
                f"Dạng: {entry.get('name_vi', '')} ({entry.get('type', '')}).",
                f"Quy luật: {entry.get('rule_vi', '')}",
                "Cách giải:",
            ]
            lines.extend(f"{index}. {step}" for index, step in enumerate(entry.get("steps_vi", []), start=1))
            if entry.get("variants"):
                lines.append("Biến thể:")
                for variant in entry["variants"]:
                    lines.append(
                        f"- {variant.get('name_vi', '')}: {variant.get('rule_vi', '')} "
                        + " | ".join(variant.get("steps_vi", []))
                    )
            if entry.get("traps_vi"):
                lines.append("Bẫy thường gặp: " + "; ".join(entry["traps_vi"]))
            blocks.append("\n".join(lines))
        documents.append(
            {
                "title": f"{label} question types: rules and solving methods (paraphrased study guide)",
                "source": _SOURCE,
                "content": "\n\n".join(blocks) + _STRATEGY_NOTE + _DISCLAIMER,
                "metadata": {
                    "kind": f"{skill}_question_type_strategies",
                    "skill": skill,
                    "language": "vi",
                    "verified": False,
                },
            }
        )
    return documents


def master_method_documents() -> list[dict[str, Any]]:
    """One retrievable guide per consolidated method (skim, scan, locate, full sentence)."""
    try:
        with _MASTER_FILE.open(encoding="utf-8") as handle:
            entries = json.load(handle)
    except (OSError, ValueError):
        return []
    documents: list[dict[str, Any]] = []
    for entry in entries:
        lines = [
            f"Tên phương pháp: {entry.get('title_vi', '')}.",
            f"Quy luật: {entry.get('rule_vi', '')}",
            "Cách làm:",
        ]
        lines.extend(f"{index}. {step}" for index, step in enumerate(entry.get("steps_vi", []), start=1))
        for row in entry.get("matrix", []):
            lines.append(
                f"- {row.get('type', '')}: chế độ {row.get('mode', '')}; "
                f"vị trí {row.get('locate', '')}; đáp án {row.get('answer_shape', '')}"
            )
        if entry.get("traps_vi"):
            lines.append("Bẫy thường gặp: " + "; ".join(entry["traps_vi"]))
        documents.append(
            {
                "title": str(entry.get("title_vi", "Master method")),
                "source": _SOURCE,
                "content": "\n".join(lines) + _STRATEGY_NOTE + _DISCLAIMER,
                "metadata": {
                    "kind": "master_method",
                    "method_id": entry.get("id"),
                    "skill": "reading_listening",
                    "language": "vi",
                    "verified": False,
                },
            }
        )
    return documents


def seed_documents() -> list[dict[str, Any]]:
    """Return original knowledge documents plus per-skill solving-method guides."""
    documents: list[dict[str, Any]] = [
        {
            "title": "Writing criteria overview (paraphrased study guide)",
            "source": _SOURCE,
            "content": (
                "Writing practice is usually reviewed through four broad lenses. "
                "First, task fulfilment: does the response answer the exact question, "
                "use an appropriate format for the task, and develop ideas with enough "
                "support? Second, organisation: are ideas grouped into paragraphs with a "
                "clear progression, and do linking expressions show real relationships "
                "such as contrast, cause and example? Third, vocabulary: is wording "
                "precise, collocationally natural and varied without sounding forced? "
                "Fourth, language control: are sentences formed accurately, with reliable "
                "articles, agreement, punctuation and a mix of simple and complex patterns?\n\n"
                "A practical revision routine: underline the thesis or purpose, circle "
                "each linker and check its meaning, replace two vague words with precise "
                "ones, then read each sentence aloud to find boundary errors. Track your "
                "own repeated mistakes; fixing a recurring pattern helps more than adding "
                "longer sentences."
                + _DISCLAIMER
            ),
            "metadata": {
                "kind": "writing_criteria_overview",
                "language": "en",
                "verified": False,
            },
        },
        {
            "title": "Speaking criteria overview (paraphrased study guide)",
            "source": _SOURCE,
            "content": (
                "Speaking practice can be examined through four practical lenses. "
                "Flow and coherence concern how continuously ideas are developed, how "
                "naturally the speaker expands an answer, and whether fillers or sudden "
                "topic switches interrupt meaning. Vocabulary concerns precision and "
                "flexibility: paraphrasing keywords in the question, using topic collocations, and "
                "avoiding a small set of over-used words. Language control concerns "
                "sentence building, agreement and tense choices during spontaneous speech. "
                "Sound concerns clarity, word stress and intonation; these require actual "
                "audio to evaluate and cannot be judged from a transcript alone.\n\n"
                "Practice method: record a short answer, note three fillers, then repeat "
                "the same answer with one extra reason and one concrete example. Do not "
                "memorise scripts; a polished but rehearsed answer gives little evidence "
                "of spontaneous ability."
                + _DISCLAIMER
            ),
            "metadata": {
                "kind": "speaking_criteria_overview",
                "language": "en",
                "verified": False,
            },
        },
        {
            "title": "Skimming and scanning strategies",
            "source": _SOURCE,
            "content": (
                "Skimming means reading quickly for the overall point: look at the title, "
                "subheadings and first sentences of paragraphs, then read the remaining "
                "sentences in a relaxed sweep. Use it for questions about the main idea, "
                "the purpose of a passage or a suitable heading. Scanning means moving "
                "the eyes deliberately to locate a specific name, number, date or keyword; "
                "use it when a question already gives you a phrase to find.\n\n"
                "Useful habits: before reading, note the question type; while scanning, "
                "recognise synonyms rather than expecting identical words; after locating "
                "a candidate, read the whole sentence to check that the context matches. "
                "If a passage has several similar names, track them in a small list so "
                "that matching questions do not become guesswork."
                + _DISCLAIMER
            ),
            "metadata": {
                "kind": "reading_strategy",
                "language": "en",
                "verified": False,
            },
        },
        {
            "title": "Paraphrase guide for learners",
            "source": _SOURCE,
            "content": (
                "Paraphrasing means expressing the same meaning with different wording "
                "and structure while keeping the original claim intact. Useful techniques "
                "include: replacing a word with an accurate synonym ('important' to "
                "'significant'); changing word class ('pollute' to 'pollution'); changing "
                "voice ('people built the road' to 'the road was built'); and reordering "
                "a clause with a link such as 'because' or 'although'.\n\n"
                "Safety checks: never change numbers, dates or named entities; do not swap "
                "in a synonym that changes strength ('may' to 'must'); and keep the subject "
                "and object roles clear. In reading questions, expect the passage and the "
                "question to use different but related expressions. In writing, paraphrase "
                "the question's key idea in your introduction, but do not mechanically "
                "replace every word."
                + _DISCLAIMER
            ),
            "metadata": {
                "kind": "paraphrase_guide",
                "language": "en",
                "verified": False,
            },
        },
        {
            "title": "Common grammar errors for Vietnamese learners",
            "source": _SOURCE,
            "content": (
                "Some patterns appear frequently when Vietnamese speakers write in English. "
                "Articles: singular countable nouns usually need a/an/the; 'people is' "
                "should be 'people are' because 'people' is plural. Tense consistency: keep "
                "a clear time frame and avoid switching between past and present without a "
                "reason. Prepositions: learn them as parts of phrases ('interested in', "
                "'responsible for') instead of translating word by word.\n\n"
                "Sentence boundaries: a long chain of clauses joined only by commas is hard "
                "to follow; split it or use a suitable conjunction. Word choice: repeated "
                "'very' often signals that a more precise adjective would be better "
                "('very important' to 'crucial'). Mechanics: capitalise after a full stop "
                "and avoid double spaces. Review your own errors by category; repeated "
                "errors deserve more practice time than one-off slips."
                + _DISCLAIMER
            ),
            "metadata": {
                "kind": "grammar_errors_vietnamese_learners",
                "language": "en",
                "verified": False,
            },
        },
        {
            "title": "IELTS task types overview",
            "source": _SOURCE,
            "content": (
                "The test has written and spoken components with several recurring task "
                "formats. Writing task 1 in the academic format asks candidates to describe "
                "visual data such as a line graph, bar chart, pie chart, table, diagram or "
                "map. The general format usually presents a letter in a formal, semi-formal "
                "or informal situation. Writing task 2 presents a prompt requiring a "
                "structured discussion, argument, problem-solution response, "
                "advantages/disadvantages discussion or a two-part question.\n\n"
                "Speaking has three connected stages: short personal answers, a longer "
                "turn from a cue card, and a discussion that develops related ideas. "
                "For every format, identify exactly what the question asks, plan a small "
                "number of main points, and leave time to check your work. Task familiarity "
                "reduces anxiety but does not replace language accuracy."
                + _DISCLAIMER
            ),
            "metadata": {
                "kind": "task_types_overview",
                "language": "en",
                "verified": False,
            },
        },
    ]
    return documents + strategy_documents() + master_method_documents()
