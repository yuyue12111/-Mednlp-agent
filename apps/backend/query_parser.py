# -*- coding: utf-8 -*-
"""Query parsing utilities for the medical NLP backend."""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, Tuple


class NLPProcessor:
    """Parse natural-language clinical screening queries into structured conditions."""

    def __init__(self) -> None:
        self.query_patterns: Dict[str, Dict[str, Iterable[str]]] = {
            "age": {
                "patterns": [
                    r"年龄\s*[<>≤≥=]\s*\d+",
                    r"年龄\s*(大于|小于|高于|低于|不少于|不超过)\s*\d+",
                    r"\d+\s*[-~到至]\s*\d+\s*岁",
                ],
                "keywords": ["年龄", "岁", "周岁"],
            },
            "smoking": {
                "patterns": [
                    r"(不吸烟|无吸烟史|从不吸烟|否认吸烟)",
                    r"(每天|每日).{0,4}吸烟.{0,4}\d+\s*支",
                    r"吸烟.{0,4}\d+\s*支",
                ],
                "keywords": ["吸烟", "抽烟", "烟量", "烟史"],
            },
            "surgery": {
                "patterns": [r"手术", r"切除术", r"术后", r"放疗", r"化疗"],
                "keywords": ["手术", "切除", "放疗", "化疗", "术后"],
            },
            "symptom": {
                "patterns": [r"症状", r"主诉", r"咳嗽", r"发热", r"反酸", r"烧心", r"腹痛"],
                "keywords": ["症状", "主诉", "反酸", "烧心", "咳嗽", "发热", "胸痛", "腹痛"],
            },
            "diagnosis": {
                "patterns": [r"诊断", r"确诊", r"肝硬化", r"高血压", r"糖尿病", r"肿瘤"],
                "keywords": ["诊断", "确诊", "肝硬化", "高血压", "糖尿病", "肿瘤", "癌"],
            },
            "organ": {
                "patterns": [r"肝功能", r"肾功能", r"肝肾功能", r"凝血功能"],
                "keywords": ["肝功能", "肾功能", "肝肾", "凝血", "功能正常", "异常"],
            },
            "alcohol": {
                "patterns": [r"饮酒", r"喝酒", r"酒精", r"戒酒", r"不饮酒"],
                "keywords": ["饮酒", "喝酒", "酒精", "戒酒", "不饮酒"],
            },
        }

        self.known_symptoms = [
            "咳嗽",
            "发热",
            "头痛",
            "腹痛",
            "胸痛",
            "呼吸困难",
            "反酸",
            "烧心",
            "胃食管反流",
        ]
        self.known_diagnoses = [
            "高血压",
            "糖尿病",
            "冠心病",
            "肝炎",
            "结核",
            "肿瘤",
            "肝硬化",
            "胃食管反流病",
            "食管胃底静脉曲张",
        ]

    def parse_clinical_query(self, query: str) -> Dict[str, Any]:
        query = query.strip()
        query_type, confidence = self._detect_query_type(query)
        condition = self._extract_condition(query_type, query)
        return {
            "type": query_type,
            "condition": condition,
            "confidence": confidence,
            "original_query": query,
        }

    def _detect_query_type(self, query: str) -> Tuple[str, float]:
        if not query:
            return "unknown", 0.0

        scores: Dict[str, float] = {}
        for query_type, config in self.query_patterns.items():
            keyword_hits = sum(1 for keyword in config["keywords"] if keyword in query)
            pattern_hit = any(re.search(pattern, query, re.IGNORECASE) for pattern in config["patterns"])
            score = min(keyword_hits * 0.22, 0.66)
            if pattern_hit:
                score += 0.34
            scores[query_type] = min(score, 1.0)

        best_type = max(scores, key=scores.get)
        best_score = scores[best_type]
        if best_score == 0:
            return "unknown", 0.0
        return best_type, best_score

    def _extract_condition(self, query_type: str, query: str) -> Dict[str, Any]:
        condition: Dict[str, Any] = {"type": query_type}

        if query_type == "age":
            range_match = re.search(r"(\d+)\s*[-~到至]\s*(\d+)\s*岁", query)
            if range_match:
                condition["operator"] = "range"
                condition["min"] = int(range_match.group(1))
                condition["max"] = int(range_match.group(2))
                return condition

            comparisons = [
                (r"(?:年龄)?\s*[<≤]\s*(\d+)\s*岁", "<"),
                (r"(?:年龄)?\s*[>≥]\s*(\d+)\s*岁", ">"),
                (r"年龄\s*小于\s*(\d+)\s*岁", "<"),
                (r"年龄\s*大于\s*(\d+)\s*岁", ">"),
                (r"年龄\s*不超过\s*(\d+)\s*岁", "<="),
                (r"年龄\s*不少于\s*(\d+)\s*岁", ">="),
            ]
            for pattern, operator in comparisons:
                match = re.search(pattern, query)
                if match:
                    condition["operator"] = operator
                    condition["threshold"] = int(match.group(1))
                    return condition

            condition["operator"] = "<"
            condition["threshold"] = self._extract_first_number(query, default=75)
            return condition

        if query_type == "smoking":
            if re.search(r"(不吸烟|无吸烟史|从不吸烟|否认吸烟)", query):
                condition["operator"] = "negation"
                condition["target"] = "smoking"
                return condition

            condition["operator"] = ">"
            condition["threshold"] = self._extract_first_number(query, default=5)
            return condition

        if query_type == "surgery":
            if "肛门" in query:
                condition["surgery_type"] = "肛门手术"
            elif "放疗" in query:
                condition["surgery_type"] = "放疗"
            elif "化疗" in query:
                condition["surgery_type"] = "化疗"
            else:
                condition["surgery_type"] = "手术"
            return condition

        if query_type == "symptom":
            for symptom in self.known_symptoms:
                if symptom in query:
                    condition["symptom"] = symptom
                    return condition
            condition["symptom"] = query.replace("相关症状", "").replace("症状", "").strip() or "症状"
            return condition

        if query_type == "diagnosis":
            for diagnosis in self.known_diagnoses:
                if diagnosis in query:
                    condition["diagnosis"] = diagnosis
                    return condition
            condition["diagnosis"] = query.replace("诊断", "").replace("确诊", "").strip() or "诊断"
            return condition

        if query_type == "organ":
            condition["target"] = "肝肾功能" if "肝肾" in query else "肝功能" if "肝" in query else "肾功能"
            condition["expected"] = "正常" if ("正常" in query or "无明显异常" in query) else "异常"
            return condition

        if query_type == "alcohol":
            condition["operator"] = "negation" if re.search(r"(不饮酒|无饮酒史|从不饮酒|戒酒)", query) else "positive"
            return condition

        return condition

    @staticmethod
    def _extract_first_number(query: str, default: int) -> int:
        match = re.search(r"(\d+)", query)
        return int(match.group(1)) if match else default
