"""Deterministic, fully offline LLM adapter.

The mock adapter is the default when no API key is configured. It recognises
the two structured prompt shapes used by ``ai_engine.assessment`` and emits
deterministic, heuristic JSON. It never invents official IELTS scores.
"""

from __future__ import annotations

import json
import re
from typing import Any


_FILLERS = ("um", "uh", "erm", "ah", "you know", "i mean", "basically", "actually")


class MockProvider:
    """Offline provider used for demos, tests and no-key deployments."""

    provider_name = "mock"

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "mock-deterministic",
        base_url: str | None = None,
        note: str | None = None,
    ) -> None:
        # Args are accepted for signature compatibility with real adapters;
        # none of them enable network access.
        self.api_key = None
        self.model = model
        self.base_url = None
        self.note = note or (
            "Deterministic offline mock provider: heuristic feedback only, "
            "no external LLM was called and no official IELTS score is implied."
        )

    def is_available(self) -> bool:
        """Always available: no network or credentials are required."""
        return True

    # -- prompt recognition -------------------------------------------------
    @staticmethod
    def _extract_json_blob(text: str) -> dict[str, Any] | None:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            value = json.loads(text[start : end + 1])
        except (ValueError, TypeError):
            return None
        return value if isinstance(value, dict) else None

    @staticmethod
    def _labelled(text: str, label: str, stop_markers: tuple[str, ...]) -> str:
        """Read a labelled field from assessment prompts (not the baseline JSON)."""
        captured: list[str] = []
        reading = False
        header = re.compile(rf"^{re.escape(label)}\s*:\s*(.*)$", re.IGNORECASE)
        stops = tuple(re.compile(rf"^{re.escape(marker)}\s*:", re.IGNORECASE) for marker in stop_markers)
        for line in str(text).splitlines():
            match = header.match(line)
            if match and not reading:
                reading = True
                if match.group(1).strip():
                    captured.append(match.group(1))
                continue
            if reading and any(stop.match(line) for stop in stops):
                break
            if reading:
                captured.append(line)
        return "\n".join(captured).strip()

    @staticmethod
    def _sentences(text: str) -> list[str]:
        return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]

    @staticmethod
    def _replace_fillers(text: str) -> str:
        result = text
        for filler in sorted(_FILLERS, key=len, reverse=True):
            result = re.sub(
                rf"\b{re.escape(filler)}\b[,]?\s*", "", result, flags=re.IGNORECASE
            )
        result = re.sub(r"\s+([,.;:!?])", r"\1", result)
        result = re.sub(r"\s{2,}", " ", result).strip()
        return result[:1].upper() + result[1:] if result else result

    # -- structured branches -----------------------------------------------
    def _writing_response(self, prompt: str) -> str:
        data = self._extract_json_blob(prompt) or {}
        essay = self._labelled(prompt, "ESSAY", ("DETERMINISTIC_BASELINE",)) or str(data.get("essay") or "")
        task_type = self._labelled(prompt, "TASK_TYPE", ("PROMPT", "ESSAY")) or str(data.get("task_type") or "task2")
        words = re.findall(r"\b[\w']+\b", essay, flags=re.UNICODE)
        markers = [
            m
            for m in ("however", "therefore", "moreover", "in addition", "as a result", "overall")
            if re.search(rf"\b{re.escape(m)}\b", essay, flags=re.IGNORECASE)
        ]
        repeated_very = len(re.findall(r"\bvery\b", essay, flags=re.IGNORECASE))
        feedback = [
            "Review the highlighted sentences and replace repeated intensifiers with precise vocabulary."
            if repeated_very > 1
            else "Keep developing each body paragraph with one clear main idea and a supporting example.",
            "Use linking devices to show the relationship between ideas, not merely to list them.",
            f"Draft length is {len(words)} words for {task_type}; compare it with the stated minimum before the exam.",
        ]
        if markers:
            feedback.append("Discourse markers already present: " + ", ".join(markers) + "; check that each is used accurately.")
        payload = {
            "criteria": {
                "task_achievement": {
                    "rationale": "Heuristic review only: check whether every part of the question is answered and sufficiently developed."
                },
                "coherence_cohesion": {
                    "rationale": "Heuristic review only: check paragraph progression and whether linking words express real logical relationships."
                },
                "lexical_resource": {
                    "rationale": "Heuristic review only: check precision and variety of wording rather than simply replacing words with longer ones."
                },
                "grammatical_range_accuracy": {
                    "rationale": "Heuristic review only: check article use, agreement and sentence-boundary control in your own sentences."
                },
            },
            "strengths": ["You supplied a full written response that can be reviewed sentence by sentence."]
            if len(words) >= 40
            else [],
            "issues": [
                {
                    "type": "word_choice",
                    "severity": "medium",
                    "original": "very",
                    "suggestion": "a more precise adjective (for example, 'significant' instead of 'very big')",
                    "explanation_vi": "Từ 'very' lặp lại làm câu thiếu cụ thể; hãy chọn tính từ chính xác hơn.",
                }
            ]
            if repeated_very > 1
            else [],
            "exercise": "Viết lại 2 câu của bạn, thay mỗi cụm 'very + adjective' bằng một tính từ chính xác hơn và giải thích vì sao.",
            "summary": " ".join(feedback),
        }
        return json.dumps(payload, ensure_ascii=False)

    def _speaking_response(self, prompt: str) -> str:
        data = self._extract_json_blob(prompt) or {}
        transcript = self._labelled(prompt, "TRANSCRIPT", ("FILLER_COUNTS", "WORDS_PER_MINUTE")) or str(data.get("transcript") or "")
        cleaned = self._replace_fillers(transcript)
        improved_source = cleaned
        for bad, good in (
            (r"\bpeople\s+is\b", "people are"),
            (r"\bvery good\b", "excellent"),
            (r"\ba lot of\b", "many"),
        ):
            improved_source = re.sub(bad, good, improved_source, flags=re.IGNORECASE)
        generic = self._sentences(improved_source)[:3]
        improved = " ".join(generic) if generic else "No answer was supplied yet."
        plain = [
            (word, replacement)
            for word, replacement in (
                ("good", "beneficial"),
                ("bad", "harmful"),
                ("thing", "aspect"),
                ("a lot of", "many"),
                ("kids", "children"),
            )
            if re.search(rf"\b{re.escape(word)}\b", transcript, flags=re.IGNORECASE)
        ]
        suggestions = [
            {
                "original": word,
                "suggestion": replacement,
                "reason_vi": f"Thay '{word}' bằng '{replacement}' để diễn đạt tự nhiên và cụ thể hơn.",
            }
            for word, replacement in plain[:4]
        ]
        payload = {
            "criteria": {
                "fluency_coherence": {
                    "rationale": "Heuristic review only: judge flow from the transcript and the supplied speech rate; pauses cannot be verified without audio."
                },
                "lexical_resource": {
                    "rationale": "Heuristic review only: check whether word choices are precise and not overly repeated."
                },
                "grammatical_range_accuracy": {
                    "rationale": "Heuristic review only: check sentence control and common article/agreement errors in the transcript."
                },
                "pronunciation": {
                    "rationale": "Not assessed: no audio analysis was performed."
                },
            },
            "feedback": [
                "Practise answering spontaneously; do not memorise model answers word for word.",
                "Extend one idea with a reason and a short example instead of adding unrelated points.",
            ],
            "vocabulary_suggestions": suggestions,
            "grammar_corrections": [],
            "improved_answer": improved,
        }
        return json.dumps(payload, ensure_ascii=False)

    # -- public API ---------------------------------------------------------
    def complete(
        self, prompt: str, system: str | None = None, max_tokens: int = 1500
    ) -> str:
        """Return deterministic, offline feedback for a prompt."""
        text = str(prompt or "")
        upper = text.upper()
        if "WRITING_ASSESSMENT_JSON" in upper:
            return self._writing_response(text)
        if "SPEAKING_ASSESSMENT_JSON" in upper:
            return self._speaking_response(text)
        subject = re.sub(r"\s+", " ", text).strip().rstrip(".")
        if len(subject) > 180:
            subject = subject[:177].rstrip() + "..."
        return (
            f"Offline heuristic completion (mock provider): {subject or '[empty prompt]'}. "
            "Next step: review the evidence in your own answer and revise one specific issue. "
            "This is practice guidance, not an official IELTS score."
        )
