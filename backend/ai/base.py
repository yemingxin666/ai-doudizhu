from __future__ import annotations
import json
import re
import asyncio
import logging
from abc import ABC, abstractmethod
from typing import AsyncGenerator
from backend.config import AIConfig

logger = logging.getLogger(__name__)

MAX_RETRIES = 2
RETRY_DELAYS = [1, 2]


class BaseAIPlayer(ABC):
    def __init__(self, config: AIConfig):
        self.config = config
        self.name = config.name

    @abstractmethod
    async def call_stream(self, system: str, user: str) -> AsyncGenerator[str, None]:
        yield ""

    async def _collect_stream(self, system: str, user: str) -> str:
        full_text = ""
        try:
            async for chunk in self.call_stream(system, user):
                full_text += chunk
        except Exception as e:
            logger.warning("[%s] stream error: %s", self.name, e)
        return full_text

    def _is_valid_output(self, text: str) -> bool:
        stripped = text.strip()
        if not stripped:
            return False
        if stripped == '{"action": "pass"}' and "[API Error" in text:
            return False
        return True

    async def get_decision(self, system: str, user: str) -> tuple[str, dict]:
        full_text = ""
        async for chunk in self.call_stream(system, user):
            full_text += chunk

        decision = self._parse_decision(full_text)
        return full_text, decision

    async def get_decision_stream(self, system: str, user: str):
        full_text = ""
        async for chunk in self.call_stream(system, user):
            full_text += chunk
            yield "text", chunk

        if not self._is_valid_output(full_text):
            for attempt in range(MAX_RETRIES):
                delay = RETRY_DELAYS[attempt] if attempt < len(RETRY_DELAYS) else 2
                logger.warning("[%s] empty/error output, retry %d/%d in %ds", self.name, attempt + 1, MAX_RETRIES, delay)
                yield "text", f"\n[输出异常，第{attempt + 1}次重试...]\n"
                await asyncio.sleep(delay)

                full_text = await self._collect_stream(system, user)
                if self._is_valid_output(full_text):
                    yield "text", full_text
                    break
            else:
                logger.error("[%s] all %d retries failed", self.name, MAX_RETRIES)
                yield "text", f"\n[{MAX_RETRIES}次重试均失败，自动pass]\n"

        decision = self._parse_decision(full_text)
        yield "decision", decision

    def _parse_decision(self, text: str) -> dict:
        # 1) ```json ... ``` 块
        code_blocks = re.findall(r'```json\s*(\{.*?\})\s*```', text, re.DOTALL)
        for block in reversed(code_blocks):
            try:
                return json.loads(block)
            except json.JSONDecodeError:
                continue

        # 2) 从后向前查找 { 开头的 JSON 对象，用括号平衡法提取
        for m in reversed(list(re.finditer(r'\{', text))):
            candidate = self._extract_json_object(text, m.start())
            if candidate and "action" in candidate:
                return candidate

        text_lower = text.lower()
        if "pass" in text_lower or "不出" in text_lower:
            return {"action": "pass"}

        return {"action": "pass"}

    @staticmethod
    def _extract_json_object(text: str, start: int) -> dict | None:
        depth = 0
        for i in range(start, len(text)):
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[start:i + 1])
                    except json.JSONDecodeError:
                        return None
        return None
