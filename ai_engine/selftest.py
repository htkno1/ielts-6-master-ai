"""Offline self-test for ai_engine and rag.

Run from the project root:
    PYTHONPATH=. python -m ai_engine.selftest
"""

from __future__ import annotations

import json
import sys
from typing import Any

# Windows consoles often default to cp1252; Vietnamese output needs UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from ai_engine.adaptive import classify_mistake, recommend_next, schedule_review
from ai_engine.assessment import analyze_error_patterns, assess_speaking, assess_writing
from ai_engine.llm import get_llm_provider
from rag import chunk_document, embed, search_chunks, seed_documents


def _preview(value: Any, limit: int = 500) -> str:
    text = json.dumps(value, ensure_ascii=False, indent=2, default=str)
    return text if len(text) <= limit else text[:limit] + "\n... [truncated]"


def main() -> None:
    print("=== ai_engine offline self-test ===")

    provider = get_llm_provider()
    print(f"[1] provider: name={provider.provider_name} available={provider.is_available()}")
    print("    note:", provider.note)
    print("    generic completion:", provider.complete("Explain the plan briefly.")[:220])

    essay = (
        "Many people is thinking that technology very good for education. "
        "I think it is very important. I think students can learn online. "
        "in addition,  it gives access to  many resources."
        "\n\n"
        "However, a student need guidance. Teachers should help  them because "
        "they need feedback on their work."
        "\n\n"
        "Overall, the benefits are significant but the challenges are real, so "
        "schools should combine online tools with classroom support."
    )
    writing = assess_writing(
        prompt="Discuss the advantages and disadvantages of online learning.",
        task_type="task2",
        essay=essay,
        provider=provider,
    )
    print("\n[2] writing keys:", sorted(writing))
    print("    estimated range:", writing["estimated_band_range"], "provider:", writing["provider"])
    print("    criteria:", _preview(writing["criteria"], 1200))
    print("    issues:", _preview(writing["issues"], 900))
    print("    corrections:", _preview(writing["corrected_sentences"], 700))
    print("    exercise:", _preview(writing["exercise"], 600))

    transcript = (
        "Um, I think the best thing about my city is, you know, the parks. "
        "There are many trees and it is very good for kids. People is happy there. "
        "I go there every weekend with my family and we talk about our week."
    )
    speaking = assess_speaking(
        part=2,
        question="Describe a place in your city that you enjoy visiting.",
        transcript=transcript,
        filler_counts={"um": 1, "you know": 1},
        words_per_minute=118,
        provider=provider,
    )
    print("\n[3] speaking keys:", sorted(speaking))
    print("    estimated range:", speaking["estimated_band_range"], "confidence:", speaking["confidence"])
    print("    metrics:", _preview(speaking["metrics"], 500))
    print("    feedback:", _preview(speaking["feedback"], 700))
    print("    grammar corrections:", _preview(speaking["grammar_corrections"], 500))
    print("    improved answer:", speaking["improved_answer"][:200])

    short = assess_speaking(
        part=1, question="Where do you live?", transcript="Um, in Hanoi.",
        filler_counts={}, words_per_minute=0, provider=provider,
    )
    print("    short-answer confidence:", short["confidence"])
    print("    short-answer feedback:", short["feedback"][0])

    patterns = analyze_error_patterns(
        [
            {"category": "grammar", "original": "people is"},
            {"type": "grammar", "original": "a student need"},
            {"type": "grammar", "original": "is problem"},
            {"text": "from my point of view", "category": "word choice"},
        ]
    )
    print("\n[4] error patterns:", _preview(patterns, 600))

    recommendation = recommend_next(
        profile={"weaknesses": ["reading"], "target_band": 6.0},
        attempts=[
            {"skill": "reading", "score": 4, "total": 10},
            {"skill": "reading", "score": 5, "total": 10},
            {"skill": "listening", "score": 9, "total": 10},
        ],
        mistakes=[
            {"category": "comprehension", "count": 3, "original": "main idea"},
            {"category": "grammar", "original": "people is"},
        ],
        vocabulary=[
            {"id": "vocab_001", "word": "significant", "due_at": "2020-01-01T00:00:00Z"},
            {"id": "vocab_002", "word": "crucial", "interval_days": 6},
        ],
        target_band=6.0,
    )
    print("\n[5] recommendation:", _preview(recommendation, 1200))

    print("\n[6] classify_mistake:")
    for text in ("missing article before singular noun", "lỗi phát âm / nhấn âm", "ran out of time", "something odd"):
        print(f"    {text!r} -> {classify_mistake(text)}")
    print("    schedule_review(current_interval=6, repetitions=2, rating=4):",
          schedule_review(current_interval=6, repetitions=2, rating=4))
    print("    schedule_review(current_interval=6, repetitions=2, rating=1):",
          schedule_review(current_interval=6, repetitions=2, rating=1))

    docs = seed_documents()
    chunks: list[dict[str, Any]] = []
    for doc in docs:
        for part in chunk_document(doc["content"], chunk_size=320, overlap=40):
            chunks.append({**part, **{key: doc[key] for key in ("title", "source", "metadata")}})
    print(f"\n[7] seed docs: {len(docs)}; chunks: {len(chunks)}")
    print("    first chunk:", _preview(chunks[0], 400))

    vector = embed("grammar articles and people is")
    print(f"    embed length: {len(vector)}; first three: {[round(x, 4) for x in vector[:3]]}")
    hits = search_chunks(chunks, "grammar articles people is", top_k=2)
    print("    search hits:", _preview(hits, 1000))
    filtered = search_chunks(chunks, "speaking criteria", top_k=2,
                             metadata_filter={"kind": "speaking_criteria_overview"})
    print("    filtered kinds:", [h["metadata"].get("kind") for h in filtered])

    print("\nSELFTEST COMPLETE (all offline paths executed).")


if __name__ == "__main__":
    main()
