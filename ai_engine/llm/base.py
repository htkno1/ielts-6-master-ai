"""Provider-neutral LLM interface."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMProvider(Protocol):
    """Minimal contract every LLM adapter must satisfy.

    Implementations must never raise from :meth:`complete`; on failure they
    return a string that is clearly marked as an error and report
    ``is_available() == False``.
    """

    provider_name: str

    def complete(
        self, prompt: str, system: str | None = None, max_tokens: int = 1500
    ) -> str:
        """Return a completion for ``prompt`` (or a marked error string)."""
        ...

    def is_available(self) -> bool:
        """Whether the provider can currently produce real completions."""
        ...
