# -*- coding: utf-8 -*-
"""Local domain knowledge retrieval for medical NLP code generation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Dict, Iterable, List


@dataclass
class KnowledgeExample:
    task_id: str
    label: str
    split: str
    question: str
    fhir_fsh: str
    reference_code: str
    service_code: str
    path: str
    score: float = 0.0


class DomainKnowledgeBase:
    """Build a lightweight searchable index from existing task folders."""

    LABEL_KEYWORDS: Dict[str, Iterable[str]] = {
        "Age": ["年龄", "岁", "周岁", "age"],
        "SmokingStatus": ["吸烟", "抽烟", "烟史", "戒烟", "smoking"],
        "TherapyorSurgery": ["手术", "切除", "治疗", "放疗", "化疗", "术后", "surgery"],
        "Diagnostic": ["诊断", "确诊", "diagnostic"],
        "Disease": ["疾病", "病史", "肝炎", "高血压", "糖尿病", "disease"],
        "Symptom": ["症状", "主诉", "咳嗽", "发热", "疼痛", "symptom"],
        "LaboratoryExaminations": ["检查", "检验", "血", "指标", "laboratory"],
        "NeoplasmStatus": ["肿瘤", "癌", "转移", "分期", "neoplasm"],
        "Gender": ["性别", "男", "女", "gender"],
        "AlcoholConsumer": ["饮酒", "喝酒", "酒精", "alcohol"],
        "OrganorTissueStatus": ["器官", "组织", "肝功能", "肾功能", "organ"],
        "Consent": ["知情", "同意", "consent"],
        "RiskAssessment": ["风险", "评估", "risk"],
        "Device": ["设备", "器械", "device"],
        "Encounter": ["就诊", "入院", "encounter"],
    }

    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root
        self.examples = self._load_examples()

    def retrieve(self, query: str, query_type: str = "unknown", top_k: int = 3) -> List[KnowledgeExample]:
        scored: List[KnowledgeExample] = []
        query_tokens = set(_tokenize(query))
        query_lower = query.lower()

        for example in self.examples:
            score = 0.0
            label = example.label
            if query_type != "unknown" and _query_type_matches_label(query_type, label):
                score += 3.0
            for keyword in self.LABEL_KEYWORDS.get(label, []):
                if keyword.lower() in query_lower:
                    score += 1.5
            question_tokens = set(_tokenize(example.question))
            if query_tokens and question_tokens:
                score += len(query_tokens & question_tokens) / max(len(query_tokens | question_tokens), 1)
            if query and query in example.question:
                score += 1.0
            if example.reference_code:
                score += 0.2

            scored.append(KnowledgeExample(**{**example.__dict__, "score": round(score, 4)}))

        return sorted(scored, key=lambda item: item.score, reverse=True)[:top_k]

    def _load_examples(self) -> List[KnowledgeExample]:
        examples: List[KnowledgeExample] = []
        for split, folder_name in (("train", "agent_train"), ("test", "agent_test")):
            data_dir = self.project_root / "data" / folder_name
            if not data_dir.exists():
                continue
            for task_dir in sorted(path for path in data_dir.iterdir() if path.is_dir()):
                label = _extract_label(task_dir.name)
                reference_code = _read_first_existing(task_dir, ["nlp.py", "transformer_nlp.py"], limit=18000)
                examples.append(KnowledgeExample(
                    task_id=task_dir.name,
                    label=label,
                    split=split,
                    question=_read_text(task_dir / "question.txt", limit=3000),
                    fhir_fsh=_read_text(task_dir / "fhir_fsh.txt", limit=8000),
                    reference_code=reference_code,
                    service_code=_read_text(task_dir / "service.py", limit=8000),
                    path=str(task_dir),
                ))
        return examples


def _read_text(path: Path, limit: int = 12000) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="ignore")[:limit]


def _read_first_existing(task_dir: Path, names: Iterable[str], limit: int) -> str:
    for name in names:
        content = _read_text(task_dir / name, limit=limit)
        if content:
            return content
    return ""


def _extract_label(folder_name: str) -> str:
    if "_" not in folder_name:
        return folder_name
    return folder_name.split("_", 1)[1]


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9_]+", text or "")


def _query_type_matches_label(query_type: str, label: str) -> bool:
    mapping = {
        "age": "Age",
        "smoking": "SmokingStatus",
        "surgery": "TherapyorSurgery",
        "symptom": "Symptom",
        "diagnosis": "Diagnostic",
        "organ": "OrganorTissueStatus",
        "alcohol": "AlcoholConsumer",
    }
    return mapping.get(query_type) == label
