from __future__ import annotations
from typing import AsyncGenerator
import anthropic
from .base import BaseAIPlayer
from backend.config import AIConfig


class ClaudePlayer(BaseAIPlayer):
    def __init__(self, config: AIConfig):
        super().__init__(config)
        self.client = anthropic.AsyncAnthropic(
            api_key=config.api_key,
            base_url=config.base_url,
        )

    async def call_stream(self, system: str, user: str) -> AsyncGenerator[str, None]:
        try:
            async with self.client.messages.stream(
                model=self.config.model,
                max_tokens=1024,
                system=system,
                messages=[{"role": "user", "content": user}],
            ) as stream:
                async for text in stream.text_stream:
                    yield text
        except Exception as e:
            yield f"\n[API Error: {e}]\n"
            yield '{"action": "pass"}'
