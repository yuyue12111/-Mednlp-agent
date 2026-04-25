# -*- coding: utf-8 -*-
"""Runtime execution helpers for generated NLP code."""

from __future__ import annotations

import json as json_module
import os
import subprocess
import sys
from typing import Any, Dict, List


class CodeExecutor:
    """Execute generated NLP code and parse the produced FHIR bundle."""

    def execute(self, code: str, case_reports: List[Dict[str, Any]], patient_id: str = "test-patient-123") -> Dict[str, Any]:
        try:
            wrapper_code = f'''
import json as json_module

{code}

try:
    generator = FHIRResourceBundleGenerator("http://localhost:3456/api/fhir/baseDstu4")
except TypeError:
    generator = FHIRResourceBundleGenerator()
bundle = generator.parse_clinical_text_to_fhir_bundle(
    "{patient_id}",
    json_module.loads(\'\'\'{json_module.dumps(case_reports)}\'\'\')
)
print(json_module.dumps(bundle, ensure_ascii=False))
'''

            env = os.environ.copy()
            env["PYTHONUTF8"] = "1"
            env["PYTHONIOENCODING"] = "utf-8"

            result = subprocess.run(
                [sys.executable, "-X", "utf8", "-c", wrapper_code],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                cwd=os.getcwd(),
                env=env,
            )

            if result.returncode != 0:
                return {
                    "success": False,
                    "error": f"执行失败 (返回码 {result.returncode})",
                    "stderr": result.stderr,
                    "output": result.stdout,
                }

            output = result.stdout.strip()
            try:
                bundle = json_module.loads(output)
            except json_module.JSONDecodeError:
                bundle = self._extract_last_json_object(output)

            return {
                "success": True,
                "bundle": bundle,
                "output": result.stdout,
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "代码执行超时 (30秒)",
            }
        except Exception as exc:
            return {
                "success": False,
                "error": f"执行异常: {str(exc)}",
            }

    @staticmethod
    def _extract_last_json_object(output: str) -> Dict[str, Any]:
        for line in reversed(output.splitlines()):
            candidate = line.strip()
            if not candidate.startswith("{"):
                continue
            try:
                return json_module.loads(candidate)
            except json_module.JSONDecodeError:
                continue
        raise json_module.JSONDecodeError("No JSON object found", output, 0)
