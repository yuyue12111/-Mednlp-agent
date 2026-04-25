# -*- coding: utf-8 -*-
"""Smoke test for the current Flask backend under apps/backend."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "apps" / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app import create_app  # noqa: E402


def main() -> None:
    app = create_app()
    with app.test_client() as client:
        health = client.get("/api/health")
        print("Health:", health.status_code, health.get_json()["status"])

        preprocess = client.post("/api/preprocess", json={
            "text": "患者男性，65岁。吸烟20年。否认高血压病史。",
            "patient_id": "P001",
        })
        preprocess_body = preprocess.get_json()
        print("Preprocess:", preprocess.status_code, preprocess_body["success"])
        case_reports = preprocess_body["result"]["case_reports"]

        generated = client.post("/api/generate-code", json={
            "clinical_query": "不吸烟",
            "mode": "template",
            "case_reports": case_reports,
            "patient_id": "P001",
        })
        generated_body = generated.get_json()
        print(
            "Generate:",
            generated.status_code,
            generated_body["success"],
            generated_body["generation_mode"],
            generated_body["metadata"]["query_type"],
        )

        executed = client.post("/api/execute-code", json={
            "code": generated_body["code"],
            "case_reports": case_reports,
            "patient_id": "P001",
        })
        executed_body = executed.get_json()
        print("Execute:", executed.status_code, executed_body["success"], executed_body.get("summary"))


if __name__ == "__main__":
    main()
