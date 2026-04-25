# -*- coding: utf-8 -*-
"""Mocked Agent pipeline test without calling DeepSeek."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "apps" / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from agent_config import AgentConfig  # noqa: E402
from agent_generator import AgentCodeGenerator  # noqa: E402
from code_executor import CodeExecutor  # noqa: E402
from deepseek_client import LLMResponse  # noqa: E402
from query_parser import NLPProcessor  # noqa: E402


class FakeLLMClient:
    def chat(self, messages, temperature=0.15):
        return LLMResponse(content=GENERATED_CODE, model="fake-deepseek")


GENERATED_CODE = r'''
import uuid
from typing import Any, Dict, List


class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu4"):
        self.fhir_api_base = fhir_api_base

    def parse_clinical_text_to_fhir_bundle(
        self,
        patient_id: str,
        case_reports: List[Dict[str, str]],
        ai_algorithm_type: str = "nlp",
    ) -> Dict[str, Any]:
        entries = []
        for report in case_reports:
            text = report.get("text", "")
            if "不吸烟" not in text:
                continue
            entries.append({
                "resource": {
                    "resourceType": "Observation",
                    "id": str(uuid.uuid4()),
                    "status": "final",
                    "subject": {"reference": f"Patient/{patient_id}"},
                    "text": {"status": "generated", "div": f"<div>{text}</div>"},
                    "code": {"text": "吸烟状态"},
                    "interpretation": [{"coding": [{"code": "POS", "display": "符合"}]}],
                    "valueString": "不吸烟",
                    "note": [{"text": "识别为不吸烟"}],
                },
                "request": {"method": "POST", "url": "Observation"},
            })
        return {"resourceType": "Bundle", "type": "transaction", "total": len(entries), "entry": entries}
'''


def main() -> None:
    parser = NLPProcessor()
    parsed = parser.parse_clinical_query("不吸烟")
    generator = AgentCodeGenerator(
        PROJECT_ROOT,
        AgentConfig(
            api_key="fake",
            base_url="https://api.deepseek.com",
            model="fake-deepseek",
            max_repair_rounds=2,
        ),
        CodeExecutor(),
        llm_client=FakeLLMClient(),
    )
    result = generator.generate(
        "不吸烟",
        parsed,
        case_reports=[{"text": "患者不吸烟。", "timestamp": "2023-01-01T00:00:00", "topic": "个人史"}],
        patient_id="P001",
        execute_for_validation=True,
    )
    print("mode:", result["model"])
    print("examples:", len(result["retrieved_examples"]))
    print("repair_rounds:", result["repair_rounds"])
    print("execution:", result["execution_result"]["success"], result["execution_result"]["bundle"]["total"])


if __name__ == "__main__":
    main()
