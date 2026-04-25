# -*- coding: utf-8 -*-
"""Code generation utilities for the medical NLP backend."""

from __future__ import annotations

import json
from typing import Any, Dict


class CodeGenerator:
    """Generate executable Python snippets from parsed clinical conditions."""

    OBSERVATION_CODES: Dict[str, Dict[str, str]] = {
        "age": {"system": "http://loinc.org", "code": "30525-0", "display": "年龄"},
        "smoking": {"system": "http://loinc.org", "code": "72166-2", "display": "吸烟状态"},
        "surgery": {"system": "http://snomed.info/sct", "code": "387713003", "display": "手术史"},
        "symptom": {"system": "http://loinc.org", "code": "75325-1", "display": "症状"},
        "diagnosis": {"system": "http://loinc.org", "code": "11488-4", "display": "诊断"},
        "organ": {"system": "http://loinc.org", "code": "85353-1", "display": "器官功能"},
        "alcohol": {"system": "http://loinc.org", "code": "74013-4", "display": "饮酒状态"},
        "generic": {"system": "http://loinc.org", "code": "11502-2", "display": "临床记录"},
    }

    def generate_code(self, query_type: str, condition: Dict[str, Any]) -> str:
        runtime_config = self._build_runtime_config(query_type, condition)
        return self._render_template(runtime_config)

    def _build_runtime_config(self, query_type: str, condition: Dict[str, Any]) -> Dict[str, Any]:
        if query_type == "age":
            return {
                "query_type": "age",
                "display_name": "年龄筛选",
                "condition": {
                    "operator": condition.get("operator", "<"),
                    "threshold": condition.get("threshold", 75),
                    "min": condition.get("min"),
                    "max": condition.get("max"),
                },
                "keywords": ["年龄", "岁", "周岁"],
                "value_patterns": [
                    r"年龄[:：]?\s*(\d+)\s*岁",
                    r"(\d+)\s*岁",
                    r"(\d+)\s*周岁",
                ],
                "example_reports": [
                    {"text": "患者男性，65岁，因反复咳嗽入院。", "timestamp": "2023-10-15T08:30:00", "topic": "主诉"},
                    {"text": "基本信息：年龄72岁。", "timestamp": "2023-10-15T09:00:00", "topic": "基本信息"},
                ],
            }

        if query_type == "smoking":
            return {
                "query_type": "smoking",
                "display_name": "吸烟筛选",
                "condition": {
                    "operator": condition.get("operator", ">"),
                    "threshold": condition.get("threshold", 5),
                },
                "keywords": ["吸烟", "抽烟", "烟史", "每日吸烟", "每天吸烟"],
                "negation_keywords": ["不吸烟", "无吸烟史", "从不吸烟", "否认吸烟", "已戒烟", "戒烟"],
                "value_patterns": [
                    r"(?:每天|每日)\D{0,4}(\d+)\s*支",
                    r"吸烟\D{0,4}(\d+)\s*支",
                    r"抽烟\D{0,4}(\d+)\s*支",
                ],
                "example_reports": [
                    {"text": "患者每天吸烟10支，吸烟史20年。", "timestamp": "2023-10-15T08:30:00", "topic": "个人史"},
                    {"text": "患者否认吸烟史。", "timestamp": "2023-10-15T09:00:00", "topic": "个人史"},
                ],
            }

        if query_type == "surgery":
            surgery_type = condition.get("surgery_type", "手术")
            if surgery_type == "肛门手术":
                keywords = ["肛门", "肛瘘", "肛周", "痔", "痔疮", "直肠"]
            elif surgery_type in {"放疗", "化疗"}:
                keywords = [surgery_type]
            else:
                keywords = [surgery_type, "手术", "切除术", "术后"]
            return {
                "query_type": "surgery",
                "display_name": "手术筛选",
                "condition": {"surgery_type": surgery_type},
                "keywords": keywords,
                "generic_surgery_keywords": ["手术", "切除术", "术后", "治疗"],
                "example_reports": [
                    {"text": "患者既往行肛门瘘管切除术。", "timestamp": "2023-10-15T08:30:00", "topic": "手术史"},
                    {"text": "患者5年前行胆囊切除术。", "timestamp": "2023-10-15T09:00:00", "topic": "手术史"},
                ],
            }

        if query_type == "symptom":
            symptom = condition.get("symptom", "症状")
            keywords = [symptom]
            if symptom in {"胃食管反流", "反酸", "烧心"}:
                keywords.extend(["反酸", "烧心", "反流"])
            return {
                "query_type": "symptom",
                "display_name": "症状筛选",
                "condition": {"symptom": symptom},
                "keywords": keywords,
                "example_reports": [
                    {"text": "患者反酸烧心3月余。", "timestamp": "2023-10-15T08:30:00", "topic": "主诉"},
                    {"text": "患者主诉间断咳嗽1周。", "timestamp": "2023-10-15T09:00:00", "topic": "主诉"},
                ],
            }

        if query_type == "diagnosis":
            diagnosis = condition.get("diagnosis", "诊断")
            return {
                "query_type": "diagnosis",
                "display_name": "诊断筛选",
                "condition": {"diagnosis": diagnosis},
                "keywords": [diagnosis],
                "example_reports": [
                    {"text": "诊断：肝硬化合并食管胃底静脉曲张。", "timestamp": "2023-10-15T08:30:00", "topic": "诊断"},
                    {"text": "患者既往有高血压病史。", "timestamp": "2023-10-15T09:00:00", "topic": "既往史"},
                ],
            }

        if query_type == "organ":
            target = condition.get("target", "肝肾功能")
            expected = condition.get("expected", "正常")
            return {
                "query_type": "organ",
                "display_name": "器官功能筛选",
                "condition": {"target": target, "expected": expected},
                "keywords": [target, "肝功能", "肾功能", "肝肾功能", "凝血功能"],
                "normal_keywords": ["正常", "无明显异常", "未见明显异常"],
                "abnormal_keywords": ["异常", "升高", "下降", "不全", "受损"],
                "example_reports": [
                    {"text": "肝肾功能未见明显异常。", "timestamp": "2023-10-15T08:30:00", "topic": "实验室检查"},
                    {"text": "ALT升高，提示肝功能异常。", "timestamp": "2023-10-15T09:00:00", "topic": "实验室检查"},
                ],
            }

        if query_type == "alcohol":
            return {
                "query_type": "alcohol",
                "display_name": "饮酒筛选",
                "condition": {"operator": condition.get("operator", "negation")},
                "keywords": ["饮酒", "喝酒", "酒精", "饮酒史"],
                "negation_keywords": ["不饮酒", "无饮酒史", "从不饮酒", "戒酒", "否认饮酒"],
                "example_reports": [
                    {"text": "患者偶有饮酒。", "timestamp": "2023-10-15T08:30:00", "topic": "个人史"},
                    {"text": "患者否认饮酒史。", "timestamp": "2023-10-15T09:00:00", "topic": "个人史"},
                ],
            }

        return {
            "query_type": "generic",
            "display_name": "通用筛选",
            "condition": condition,
            "keywords": [],
            "example_reports": [
                {"text": "患者主诉腹痛2天。", "timestamp": "2023-10-15T08:30:00", "topic": "主诉"},
            ],
        }

    def _render_template(self, config: Dict[str, Any]) -> str:
        query_type = config["query_type"]
        runtime_config = {
            **config,
            "observation_code": self.OBSERVATION_CODES.get(query_type, self.OBSERVATION_CODES["generic"]),
        }
        config_json = json.dumps(runtime_config, ensure_ascii=False, indent=4)

        template = '''# -*- coding: utf-8 -*-
"""
Auto-generated medical NLP code.
"""

import json
import re
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

CONFIG = json.loads(r"""__CONFIG__""")


class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu4"):
        self.fhir_api_base = fhir_api_base
        self.config = CONFIG

    def _extract_number(self, text: str, patterns: Optional[List[str]] = None) -> Optional[int]:
        search_patterns = patterns or self.config.get("value_patterns", [])
        for pattern in search_patterns:
            match = re.search(pattern, text)
            if not match:
                continue
            try:
                return int(match.group(1))
            except (TypeError, ValueError, IndexError):
                continue
        return None

    def _contains_any(self, text: str, keywords: Optional[List[str]] = None) -> bool:
        return any(keyword in text for keyword in (keywords or []))

    def _match_text(self, text: str) -> Tuple[bool, Optional[Any], str]:
        query_type = self.config["query_type"]
        condition = self.config.get("condition", {})

        if query_type == "age":
            age = self._extract_number(text)
            if age is None:
                return False, None, "未识别年龄"
            operator = condition.get("operator", "<")
            threshold = condition.get("threshold", 75)
            if operator == "range":
                lower = condition.get("min", 0)
                upper = condition.get("max", 200)
                matched = lower <= age <= upper
                return matched, age, f"年龄={age}, 目标区间={lower}-{upper}"
            comparisons = {
                "<": age < threshold,
                "<=": age <= threshold,
                ">": age > threshold,
                ">=": age >= threshold,
            }
            matched = comparisons.get(operator, age < threshold)
            return matched, age, f"年龄={age}, 条件={operator}{threshold}"

        if query_type == "smoking":
            negation_keywords = self.config.get("negation_keywords", [])
            if condition.get("operator") == "negation":
                matched = self._contains_any(text, negation_keywords)
                return matched, None, "识别为不吸烟"

            quantity = self._extract_number(text)
            threshold = condition.get("threshold", 5)
            mentions_smoking = self._contains_any(text, self.config.get("keywords", []))
            matched = mentions_smoking and quantity is not None and quantity > threshold
            return matched, quantity, f"吸烟量={quantity}, 阈值>{threshold}"

        if query_type == "surgery":
            keywords = self.config.get("keywords", [])
            surgery_type = condition.get("surgery_type", "手术")
            if surgery_type == "手术":
                matched = self._contains_any(text, keywords)
            else:
                mentions_specific = self._contains_any(text, keywords)
                mentions_surgery = self._contains_any(text, self.config.get("generic_surgery_keywords", []))
                matched = mentions_specific and mentions_surgery
            return matched, None, f"手术类型={surgery_type}, 关键词={','.join(keywords)}"

        if query_type == "symptom":
            keywords = self.config.get("keywords", [])
            matched = self._contains_any(text, keywords)
            return matched, None, f"症状关键词={','.join(keywords)}"

        if query_type == "diagnosis":
            keywords = self.config.get("keywords", [])
            matched = self._contains_any(text, keywords)
            return matched, None, f"诊断关键词={','.join(keywords)}"

        if query_type == "organ":
            mentions_target = self._contains_any(text, self.config.get("keywords", []))
            if not mentions_target:
                return False, None, "未识别器官功能关键词"
            expected = condition.get("expected", "正常")
            if expected == "正常":
                matched = self._contains_any(text, self.config.get("normal_keywords", []))
            else:
                matched = self._contains_any(text, self.config.get("abnormal_keywords", []))
            return matched, expected, f"期望状态={expected}"

        if query_type == "alcohol":
            negation_keywords = self.config.get("negation_keywords", [])
            if condition.get("operator") == "negation":
                matched = self._contains_any(text, negation_keywords)
                return matched, "不饮酒", "识别为不饮酒"
            matched = self._contains_any(text, self.config.get("keywords", [])) and not self._contains_any(text, negation_keywords)
            return matched, "饮酒", "识别为饮酒"

        matched = bool(text.strip())
        return matched, text[:30], "通用文本匹配"

    def _build_observation(
        self,
        patient_id: str,
        text: str,
        timestamp: str,
        topic: str,
        extracted_value: Optional[Any],
        reason: str,
    ) -> Dict[str, Any]:
        code_info = self.config["observation_code"]
        observation = {
            "resourceType": "Observation",
            "id": str(uuid.uuid4()),
            "status": "final",
            "text": {
                "status": "generated",
                "div": f"<div><p>筛选类型: {self.config['display_name']}</p><p>来源主题: {topic}</p><p>匹配说明: {reason}</p><p>原文片段: {text}</p></div>",
            },
            "code": {
                "coding": [{
                    "system": code_info["system"],
                    "code": code_info["code"],
                    "display": code_info["display"],
                }]
            },
            "subject": {"reference": f"Patient/{patient_id}"},
            "effectiveDateTime": timestamp,
            "interpretation": [{
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                    "code": "POS",
                    "display": "符合",
                }]
            }],
            "note": [{"text": reason}],
        }

        if isinstance(extracted_value, (int, float)):
            observation["valueQuantity"] = {
                "value": extracted_value,
                "unit": "count",
                "system": "http://unitsofmeasure.org",
                "code": "{score}",
            }
        elif extracted_value is not None:
            observation["valueString"] = str(extracted_value)
        else:
            observation["valueString"] = reason

        return observation

    def parse_clinical_text_to_fhir_bundle(
        self,
        patient_id: str,
        case_reports: List[Dict[str, str]],
        ai_algorithm_type: str = "nlp",
    ) -> Dict[str, Any]:
        entries: List[Dict[str, Any]] = []

        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            topic = report.get("topic", "未分类")
            matched, extracted_value, reason = self._match_text(text)
            if not matched:
                continue

            observation = self._build_observation(
                patient_id=patient_id,
                text=text,
                timestamp=timestamp,
                topic=topic,
                extracted_value=extracted_value,
                reason=reason,
            )
            entries.append({
                "resource": observation,
                "request": {"method": "POST", "url": "Observation"},
            })

        return {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries,
        }


if __name__ == "__main__":
    generator = FHIRResourceBundleGenerator()
    bundle = generator.parse_clinical_text_to_fhir_bundle(
        "test-patient",
        CONFIG.get("example_reports", []),
    )
    print(json.dumps(bundle, ensure_ascii=False, indent=2))
'''

        return template.replace("__CONFIG__", config_json)
