"""Factory for selecting an LLM provider by name."""

from __future__ import annotations

from .adapters.mock import MockProvider
from .adapters.openai import OpenAIProvider
from .base import LLMProvider


def get_llm_provider(
    provider: str = "auto",
    api_key: str | None = None,
    model: str = "gpt-4o-mini",
    base_url: str | None = None,
) -> LLMProvider:
    """Create a provider.

    ``provider="auto"`` uses OpenAI when ``api_key`` is supplied and the
    deterministic offline mock otherwise. Unknown names also fall back to the
    mock; the fallback reason is documented on ``MockProvider.note`` so callers
    can surface it in UI/logs instead of silently pretending a real LLM replied.
    """
    name = str(provider or "auto").strip().lower()
    if name in {"auto", "openai", "open_ai", "gpt"}:
        if api_key:
            return OpenAIProvider(api_key=api_key, model=model, base_url=base_url)
        reason = (
            "No API key was supplied; using the deterministic offline mock provider. "
            "Set an API key and provider='openai' to enable real completions."
        )
        return MockProvider(model=model, base_url=base_url, note=reason)
    reason = (
        f"Unknown provider '{provider}'; falling back to the deterministic offline mock "
        "provider. Supported names: 'auto', 'openai', 'mock'."
    )
    return MockProvider(model=model, base_url=base_url, note=reason)
