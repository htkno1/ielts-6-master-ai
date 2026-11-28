"""OpenAI-compatible chat-completions adapter (no hardcoded credentials)."""

from __future__ import annotations

import json
from typing import Any

import httpx


_ERROR_PREFIX = "[LLM_ERROR] "


class OpenAIProvider:
    """Adapter for OpenAI's chat-completions API.

    The API key is supplied by the caller at construction time; it is never
    stored in source, logs, or returned by :meth:`complete`. Network errors,
    HTTP errors and malformed responses are converted into a clearly marked
    error string, and :meth:`is_available` then reports ``False``.
    """

    provider_name = "openai"

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        base_url: str | None = None,
        timeout: float = 20.0,
    ) -> None:
        self.api_key = str(api_key or "").strip()
        self.model = model or "gpt-4o-mini"
        self.base_url = (base_url or "https://api.openai.com/v1").rstrip("/")
        self.timeout = float(timeout)
        self._last_error: str | None = None

    def is_available(self) -> bool:
        """True only if a key was provided and no request has failed."""
        return bool(self.api_key) and self._last_error is None

    def _endpoint(self) -> str:
        if self.base_url.endswith("/chat/completions"):
            return self.base_url
        return self.base_url + "/chat/completions"

    def _fail(self, message: str) -> str:
        self._last_error = message
        return _ERROR_PREFIX + message

    def complete(
        self, prompt: str, system: str | None = None, max_tokens: int = 1500
    ) -> str:
        """Call the API and return the message text, or a marked error string.

        This method never raises, including on timeout, transport errors,
        non-2xx responses, or an unexpected response body.
        """
        if not self.api_key:
            return self._fail("No API key was supplied to OpenAIProvider.")
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": str(system)})
        messages.append({"role": "user", "content": str(prompt or "")})
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max(1, int(max_tokens)),
            "temperature": 0.2,
        }
        try:
            response = httpx.post(
                self._endpoint(),
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
            body = response.json()
            choices = body.get("choices") if isinstance(body, dict) else None
            if not isinstance(choices, list) or not choices:
                return self._fail("API response contained no completion choices.")
            message = choices[0].get("message") or {}
            content = message.get("content")
            if not isinstance(content, str):
                return self._fail("API response contained no text content.")
            self._last_error = None
            return content
        except httpx.TimeoutException:
            return self._fail(f"Request to {self._endpoint()} timed out after {self.timeout:g}s.")
        except httpx.HTTPStatusError as exc:
            return self._fail(f"API returned HTTP {exc.response.status_code}.")
        except httpx.HTTPError as exc:
            return self._fail(f"Network error while calling the LLM API: {type(exc).__name__}.")
        except (ValueError, json.JSONDecodeError):
            return self._fail("API returned a non-JSON response body.")
        except Exception as exc:  # pragma: no cover - last-resort guard
            return self._fail(f"Unexpected LLM adapter failure: {type(exc).__name__}.")
