from __future__ import annotations
from typing import AsyncGenerator
from openai import AsyncOpenAI
from .base import BaseAIPlayer
from backend.config import AIConfig


class ZhipuPlayer(BaseAIPlayer):
    def __init__(self, config: AIConfig):
        super().__init__(config)
        self.client = AsyncOpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
        )

    async def call_stream(self, system: str, user: str) -> AsyncGenerator[str, None]:
        try:
            stream = await self.client.chat.completions.create(
                model=self.config.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                max_tokens=1024,
                stream=True,
            )
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            yield f"\n[API Error: {e}]\n"
            yield '{"action": "pass"}'
