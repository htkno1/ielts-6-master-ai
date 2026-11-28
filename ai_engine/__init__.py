"""AI/LLM utilities for the IELTS learning platform.

This package is intentionally independent of ``backend``. It exposes LLM
adapters, assessment helpers and adaptive recommendation logic that can be
used by any caller (API layer, scripts, or tests).
"""

__all__ = ["llm", "assessment", "adaptive"]
