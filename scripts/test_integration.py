# -*- coding: utf-8 -*-
"""Current main-chain integration test: preprocess -> generate -> execute."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "apps" / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app import create_app  # noqa: E402


TEST_TEXT = """
患者男性，68岁。

【主诉】患者因呕血3小时急诊入院。

【既往史】患者有高血压病史10年。否认糖尿病病史。

【个人史】患者吸烟30年，每日吸烟20支。偶尔饮酒。

【诊断】肝硬化合并食管胃底静脉曲张破裂出血。
"""


def main() -> None:
    app = create_app()
    with app.test_client() as client:
        print("=" * 60)
        print("集成测试 - 当前完整流程")
        print("=" * 60)

        preprocess = client.post("/api/preprocess", json={"text": TEST_TEXT, "patient_id": "P001"})
        preprocess_body = preprocess.get_json()
        case_reports = preprocess_body["result"]["case_reports"]
        print("[1] Preprocess:", preprocess.status_code, "records=", len(case_reports))

        generated = client.post("/api/generate-code", json={
            "clinical_query": "每日吸烟超过10支",
            "mode": "auto",
            "case_reports": case_reports,
            "patient_id": "P001",
        })
        generated_body = generated.get_json()
        print("[2] Generate:", generated.status_code, generated_body["generation_mode"], generated_body["metadata"]["query_type"])
        for item in generated_body.get("generation_trace", []):
            print("   -", item["step"], item["status"], item["message"])

        executed = client.post("/api/execute-code", json={
            "code": generated_body["code"],
            "case_reports": case_reports,
            "patient_id": "P001",
        })
        executed_body = executed.get_json()
        print("[3] Execute:", executed.status_code, executed_body["success"], executed_body.get("summary"))
        print("=" * 60)


if __name__ == "__main__":
    main()
