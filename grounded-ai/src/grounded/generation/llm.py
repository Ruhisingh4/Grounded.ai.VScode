"""Client for any OpenAI-compatible chat completions API (Groq by default)."""

import logging
from typing import Optional

import httpx

from grounded.config import Settings, settings

log = logging.getLogger(__name__)


class LLMClient:
    def __init__(self, config: Settings = settings):
        self.config = config

    @property
    def enabled(self) -> bool:
        return bool(self.config.llm_api_key)

    @property
    def mode(self) -> str:
        return f"llm:{self.config.llm_model}" if self.enabled else "extractive"

    def generate(self, system: str, user: str) -> Optional[str]:
        """Return the model's reply, or None if no key is configured or the call fails."""
        if not self.enabled:
            return None
        try:
            response = httpx.post(
                self.config.llm_base_url.rstrip("/") + "/chat/completions",
                headers={"Authorization": f"Bearer {self.config.llm_api_key}"},
                json={
                    "model": self.config.llm_model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "temperature": 0.2,
                    "max_tokens": 700,
                },
                timeout=self.config.llm_timeout,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            return content.strip() or None
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
            log.warning("LLM call failed, falling back to extractive answer: %s", exc)
            return None
