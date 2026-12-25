"""Isolated REST client for local Ollama inference (no LangChain, no cloud SDKs)."""

from __future__ import annotations

import requests

from src.models.ai import AIHealthStatus
from src.utils.exceptions import AIResponseError, AIServiceUnavailableError
from src.utils.logger import get_logger

logger = get_logger(__name__)


class OllamaClient:
    """Thin, timeout-safe HTTP client for local Ollama / Llama models."""

    def __init__(
        self,
        base_url: str,
        model: str,
        timeout_seconds: float = 60.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model.strip()
        self.timeout_seconds = timeout_seconds

    def check_health(self) -> AIHealthStatus:
        """Check whether Ollama is reachable and the configured model is pulled."""
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=min(self.timeout_seconds, 5.0),
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException:
            return AIHealthStatus(
                available=False,
                base_url=self.base_url,
                model=self.model,
                model_installed=False,
                message=(
                    f"Ollama is not reachable at {self.base_url}. Core non-AI features "
                    "still work normally. Start Ollama with 'ollama serve' to enable AI features."
                ),
            )
        except ValueError:
            return AIHealthStatus(
                available=False,
                base_url=self.base_url,
                model=self.model,
                model_installed=False,
                message="Ollama responded with unexpected data. Please verify the local Ollama server.",
            )

        installed_names = [
            str(item.get("name", "")) for item in payload.get("models", []) if isinstance(item, dict)
        ]
        # Match exact name or name without tag when ":latest" is implicit
        model_installed = any(
            name == self.model or name.split(":")[0] == self.model.split(":")[0] and ":" not in self.model
            for name in installed_names
        )
        if not model_installed:
            return AIHealthStatus(
                available=True,
                base_url=self.base_url,
                model=self.model,
                model_installed=False,
                message=(
                    f"Ollama is running, but model '{self.model}' is not installed locally. "
                    f"Run 'ollama pull {self.model}' to enable AI assistance."
                ),
            )

        return AIHealthStatus(
            available=True,
            base_url=self.base_url,
            model=self.model,
            model_installed=True,
            message=f"Ollama is online with model '{self.model}'.",
        )

    def chat_json(self, system_prompt: str, user_prompt: str) -> str:
        """Send a non-streaming JSON-formatted chat request to Ollama."""
        url = f"{self.base_url}/api/chat"
        body = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            response = requests.post(url, json=body, timeout=self.timeout_seconds)
        except requests.Timeout as exc:
            logger.warning("Ollama chat request timed out after %.1fs", self.timeout_seconds)
            raise AIServiceUnavailableError(
                user_message=(
                    f"The local AI model took longer than {int(self.timeout_seconds)} seconds "
                    "to respond. Core non-AI results are still available."
                ),
                detail=str(exc),
            ) from exc
        except requests.ConnectionError as exc:
            logger.warning("Ollama connection failed at %s", self.base_url)
            raise AIServiceUnavailableError(
                user_message=(
                    f"Could not connect to Ollama at {self.base_url}. Ensure Ollama is running "
                    "('ollama serve') and try again. Non-AI features remain available."
                ),
                detail=str(exc),
            ) from exc
        except requests.RequestException as exc:
            logger.warning("Ollama HTTP request failed: %s", type(exc).__name__)
            raise AIResponseError(
                user_message="Local AI request failed unexpectedly. Please try again later.",
                detail=str(exc),
            ) from exc

        if response.status_code >= 400:
            raise AIResponseError(
                user_message=(
                    f"Ollama returned HTTP {response.status_code}. Check that model "
                    f"'{self.model}' is downloaded ('ollama pull {self.model}')."
                ),
                detail=f"Ollama HTTP {response.status_code}: {response.text[:300]}",
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise AIResponseError(
                user_message="Ollama returned an unreadable response format.",
                detail=str(exc),
            ) from exc

        content = data.get("message", {}).get("content", "")
        if not isinstance(content, str) or not content.strip():
            raise AIResponseError(
                user_message="Ollama returned an empty response. Please try again."
            )
        return content
