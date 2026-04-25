# -*- coding: utf-8 -*-
"""Configuration helpers for the Agent generation pipeline."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AgentConfig:
    api_key: str
    base_url: str
    model: str
    max_repair_rounds: int

    @property
    def has_api_key(self) -> bool:
        return bool(self.api_key)


def load_agent_config() -> AgentConfig:
    repair_rounds_raw = os.getenv("AGENT_MAX_REPAIR_ROUNDS", "2").strip()
    try:
        repair_rounds = max(0, int(repair_rounds_raw))
    except ValueError:
        repair_rounds = 2

    return AgentConfig(
        api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").strip(),
        model=os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash").strip(),
        max_repair_rounds=repair_rounds,
    )
