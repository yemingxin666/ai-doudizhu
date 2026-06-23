from __future__ import annotations
import asyncio
import re
from typing import AsyncGenerator
from google import genai
from google.genai import types
from .base import BaseAIPlayer
from backend.config import AIConfig

SIMULATE_CHUNK_SIZE = 12
SIMULATE_CHUNK_DELAY = 0.03


class GeminiPlayer(BaseAIPlayer):
    def __init__(self, config: AIConfig):
        super().__init__(config)
        self._api_version: str | None = None
        self._base_url = config.base_url
        self._api_key = config.api_key
        self.client = self._build_client('v1')

    def _build_client(self, api_version: str) -> genai.Client:
        http_options = None
        if self._base_url:
            http_options = types.HttpOptions(
                base_url=self._base_url,
                api_version=api_version,
            )
        else:
            http_options = types.HttpOptions(api_version=api_version)
        return genai.Client(
            api_key=self._api_key,
            http_options=http_options,
        )

    async def call_stream(self, system: str, user: str) -> AsyncGenerator[str, None]:
        if self._api_version is None:
            async for chunk in self._try_stream_with_fallback(system, user):
                yield chunk
        else:
            async for chunk in self._do_stream(self.client, system, user):
                yield chunk

    async def _try_stream_with_fallback(self, system: str, user: str) -> AsyncGenerator[str, None]:
        try:
            first_chunk = True
            async for chunk in self._do_stream(self.client, system, user):
                if first_chunk:
                    self._api_version = 'v1'
                    first_chunk = False
                yield chunk
        except Exception:
            self._api_version = 'v1beta'
            self.client = self._build_client('v1beta')
            async for chunk in self._do_stream(self.client, system, user):
                yield chunk

    @staticmethod
    def _split_text(text: str, size: int) -> list[str]:
        sentences = re.split(r'(?<=[。！？\n.!?])', text)
        chunks = []
        buf = ""
        for s in sentences:
            buf += s
            if len(buf) >= size:
                chunks.append(buf)
                buf = ""
        if buf:
            chunks.append(buf)
        return chunks

    async def _do_stream(self, client: genai.Client, system: str, user: str) -> AsyncGenerator[str, None]:
        try:
            stream = await client.aio.models.generate_content_stream(
                model=self.config.model,
                contents=user,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    max_output_tokens=1024,
                    thinking_config=types.ThinkingConfig(
                        include_thoughts=True,
                    ),
                ),
            )
            async for chunk in stream:
                if not chunk.candidates:
                    continue
                for part in chunk.candidates[0].content.parts:
                    if part.thought and part.text:
                        for seg in self._split_text(part.text, SIMULATE_CHUNK_SIZE):
                            yield seg
                            await asyncio.sleep(SIMULATE_CHUNK_DELAY)
                    elif part.text:
                        yield part.text
        except Exception as e:
            if self._api_version is None:
                raise
            yield f"\n[API Error: {e}]\n"
            yield '{"action": "pass"}'
