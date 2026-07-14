"""
Thin wrapper around the Groq API.

Why Groq: free tier, OpenAI-compatible chat completion API, and inference
runs on their LPUs — not your machine — so this is the right choice when
you're CPU-only. If you later want to swap providers (Gemini free tier,
local Ollama, etc.) this is the ONLY file that needs to change; every
agent calls `llm_client.complete(...)`, never the SDK directly.
"""
import json

from groq import Groq

from config.settings import settings
from src.utils.logger import get_logger

log = get_logger("llm_client")


class LLMClient:
    def __init__(self):
        if not settings.GROQ_API_KEY:
            log.warning("GROQ_API_KEY is not set — LLM calls will fail until you add it to .env")
        self._client = Groq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL

    def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.2,
                 max_tokens: int = 2000) -> str:
        """Plain text completion."""
        response = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content

    def complete_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.1,
                       max_tokens: int = 2000) -> dict:
        """
        JSON-mode completion for structured outputs (query plans, claim
        verdicts, etc). Falls back to best-effort parsing if the model
        wraps the JSON in prose or code fences.
        """
        strict_system = (
            f"{system_prompt}\n\nRespond with ONLY valid JSON. No preamble, "
            "no markdown code fences, no explanation before or after."
        )
        raw = self.complete(strict_system, user_prompt, temperature=temperature, max_tokens=max_tokens)
        cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            log.error(f"Failed to parse JSON from LLM output: {cleaned[:300]}")
            raise


llm_client = LLMClient()
