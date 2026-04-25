# -*- coding: utf-8 -*-
"""Batch candidate screening helpers."""

from __future__ import annotations

import re
from typing import Any, Dict, List

from code_executor import CodeExecutor


class BatchCandidateScreener:
    def __init__(self, executor: CodeExecutor) -> None:
        self.executor = executor

    def screen(self, code: str, patients: List[Dict[str, Any]]) -> Dict[str, Any]:
        patient_results: List[Dict[str, Any]] = []
        candidates: List[Dict[str, Any]] = []

        for patient in patients:
            result = self.executor.execute(code, patient["case_reports"], patient["patient_id"])
            if not result.get("success"):
                patient_results.append({
                    "patient_id": patient["patient_id"],
                    "patient_name": patient.get("patient_name", ""),
                    "success": False,
                    "matched": False,
                    "positive_matches": 0,
                    "total_resources": 0,
                    "error": result.get("error", "执行失败"),
                })
                continue

            bundle = result.get("bundle", {})
            evidence = _extract_evidence(bundle)
            positive_matches = len(evidence)
            patient_summary = {
                "patient_id": patient["patient_id"],
                "patient_name": patient.get("patient_name", ""),
                "success": True,
                "matched": positive_matches > 0,
                "positive_matches": positive_matches,
                "total_resources": bundle.get("total", len(bundle.get("entry", []))),
                "evidence": evidence,
                "bundle": bundle,
            }
            patient_results.append(patient_summary)
            if positive_matches > 0:
                candidates.append(patient_summary)

        return {
            "candidates": candidates,
            "patient_results": patient_results,
            "total_patients": len(patients),
            "matched_patients": len(candidates),
        }


def _extract_evidence(bundle: Dict[str, Any]) -> List[Dict[str, Any]]:
    evidence: List[Dict[str, Any]] = []
    for entry in bundle.get("entry", []) or []:
        resource = entry.get("resource", {})
        interpretation = resource.get("interpretation", [{}])[0].get("coding", [{}])[0]
        if interpretation.get("code") != "POS":
            continue
        div_text = re.sub(r"<[^>]+>", " ", resource.get("text", {}).get("div", ""))
        div_text = re.sub(r"\s+", " ", div_text).strip()
        evidence.append({
            "resource_type": resource.get("resourceType", "Resource"),
            "topic": _extract_topic(div_text) or resource.get("code", {}).get("text", ""),
            "text": div_text,
            "reason": resource.get("note", [{}])[0].get("text", ""),
            "value": resource.get("valueString")
            or resource.get("valueQuantity", {}).get("value")
            or resource.get("valueCodeableConcept", {}).get("coding", [{}])[0].get("display"),
        })
    return evidence


def _extract_topic(text: str) -> str:
    match = re.search(r"来源主题:\s*([^<\s]+)", text)
    if match:
        return match.group(1)
    return ""
