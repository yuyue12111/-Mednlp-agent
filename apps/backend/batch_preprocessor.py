# -*- coding: utf-8 -*-
"""Batch preprocessing for multi-patient unstructured clinical text."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Dict, List

from text_preprocessor import TextPreprocessor


@dataclass
class PatientDocument:
    patient_id: str
    patient_name: str
    raw_text: str
    case_reports: List[Dict[str, Any]]
    sections: Dict[str, List[Dict[str, Any]]]


class BatchTextPreprocessor:
    """Split a pasted batch of clinical notes into patient-level case reports."""

    MARKER_PATTERN = re.compile(
        r"^\s*(?:-{2,}\s*)?(?:(患者|病例|候选人)\s*)?"
        r"(?P<id>P\d{1,4}|\d{1,4}|[A-Za-z]{1,6}\d{1,4}|[一二三四五六七八九十]+)"
        r"(?:\s*[：:、\-\s]\s*(?P<name>[^\n：:]{0,20}))?\s*$",
        re.IGNORECASE,
    )

    def __init__(self, text_preprocessor: TextPreprocessor) -> None:
        self.text_preprocessor = text_preprocessor

    def preprocess_batch(self, raw_batch_text: str) -> List[Dict[str, Any]]:
        chunks = self._split_patient_chunks(raw_batch_text)
        patients: List[Dict[str, Any]] = []
        for index, chunk in enumerate(chunks, start=1):
            patient_id = chunk.get("patient_id") or f"P{index:03d}"
            patient_name = chunk.get("patient_name") or f"候选人{index}"
            raw_text = chunk["raw_text"].strip()
            result = self.text_preprocessor.preprocess_with_sections(raw_text, patient_id)
            patients.append({
                "patient_id": patient_id,
                "patient_name": patient_name,
                "raw_text": raw_text,
                "case_reports": result["case_reports"],
                "sections": result["sections"],
            })
        return patients

    def _split_patient_chunks(self, raw_batch_text: str) -> List[Dict[str, str]]:
        text = (raw_batch_text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
        if not text:
            return []

        marker_chunks = self._split_by_marker_lines(text)
        if len(marker_chunks) > 1:
            return marker_chunks

        paragraph_chunks = [
            part.strip()
            for part in re.split(r"\n\s*\n\s*\n+", text)
            if len(part.strip()) >= 12
        ]
        if len(paragraph_chunks) > 1:
            return [
                {
                    "patient_id": f"P{index:03d}",
                    "patient_name": f"候选人{index}",
                    "raw_text": chunk,
                }
                for index, chunk in enumerate(paragraph_chunks, start=1)
            ]

        return [{
            "patient_id": "P001",
            "patient_name": "候选人1",
            "raw_text": text,
        }]

    def _split_by_marker_lines(self, text: str) -> List[Dict[str, str]]:
        chunks: List[Dict[str, str]] = []
        current: Dict[str, str] | None = None
        body_lines: List[str] = []

        for line in text.split("\n"):
            match = self.MARKER_PATTERN.match(line)
            if match and self._looks_like_patient_marker(line):
                if current and body_lines:
                    current["raw_text"] = "\n".join(body_lines).strip()
                    chunks.append(current)
                marker_id = match.group("id")
                patient_id = _normalize_patient_id(marker_id, len(chunks) + 1)
                patient_name = (match.group("name") or "").strip() or f"候选人{len(chunks) + 1}"
                current = {
                    "patient_id": patient_id,
                    "patient_name": patient_name,
                    "raw_text": "",
                }
                body_lines = []
            else:
                body_lines.append(line)

        if current and body_lines:
            current["raw_text"] = "\n".join(body_lines).strip()
            chunks.append(current)

        return [chunk for chunk in chunks if chunk["raw_text"]]

    @staticmethod
    def _looks_like_patient_marker(line: str) -> bool:
        stripped = line.strip()
        if len(stripped) > 32:
            return False
        return bool(re.search(r"患者|病例|候选人|^P\d+|^\d+[：:、\-\s]", stripped, re.IGNORECASE))


def _normalize_patient_id(raw_id: str, fallback_index: int) -> str:
    raw = (raw_id or "").strip()
    if not raw:
        return f"P{fallback_index:03d}"
    if re.fullmatch(r"\d{1,4}", raw):
        return f"P{int(raw):03d}"
    if re.fullmatch(r"[一二三四五六七八九十]+", raw):
        return f"P{fallback_index:03d}"
    if raw.upper().startswith("P"):
        digits = re.sub(r"\D", "", raw)
        if digits:
            return f"P{int(digits):03d}"
    return raw.upper()
