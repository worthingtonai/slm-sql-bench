"""
Ollama model backend.

Calls a local Ollama server to generate SQL from a prompt.
Ollama runs by default at http://localhost:11434.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from slm_sql_bench.models.base import ModelBackend


@dataclass(frozen=True)
class OllamaBackend(ModelBackend):
    """
    Backend that calls Ollama's local HTTP API.

    Attributes:
        model: Ollama model name (e.g. "qwen2.5:3b-instruct").
        url: Ollama generate endpoint URL.
        temperature: Sampling temperature (0.0 recommended for reproducibility).
        timeout_seconds: Request timeout.
    """

    model: str
    url: str = "http://localhost:11434/api/generate"
    temperature: float = 0.0
    timeout_seconds: float = 300.0

    def generate_sql(self, prompt: str) -> str:
        """
        Generate SQL by calling Ollama.

        Args:
            prompt: Prompt string.

        Returns:
            Model output text (expected to be SQL).

        Raises:
            RuntimeError: If Ollama is unreachable or returns an error.
        """
        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": 200,  # limit generated tokens for speed
            },
        }

        request = Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError) as exc:
            raise RuntimeError(f"Ollama request failed: {exc}") from exc

        text = str(data.get("response", "")).strip()
        if not text:
            raise RuntimeError(f"Ollama returned empty response: keys={sorted(data.keys())}")
        return text
    