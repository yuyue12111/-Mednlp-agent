# -*- coding: utf-8 -*-
"""DeepSeek client wrapper using the OpenAI-compatible API."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict

from agent_config import AgentConfig


@dataclass
class LLMResponse:
    content: str
    model: str


class DeepSeekClient:
    def __init__(self, config: AgentConfig) -> None:
        self.config = config

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.15) -> LLMResponse:
        if not self.config.has_api_key:
            raise RuntimeError("缺少 DEEPSEEK_API_KEY，无法调用 DeepSeek API")

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("缺少 openai 依赖，请先安装 apps/backend/requirements.txt") from exc

        client = OpenAI(api_key=self.config.api_key, base_url=self.config.base_url)
        response = client.chat.completions.create(
            model=self.config.model,
            messages=messages,
            temperature=temperature,
        )
        content = response.choices[0].message.content if response.choices else ""
        if not content:
            raise RuntimeError("DeepSeek API 返回空内容")
        return LLMResponse(content=content, model=self.config.model)
