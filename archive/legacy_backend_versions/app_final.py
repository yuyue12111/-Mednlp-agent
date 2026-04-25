#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
医学NLP代码自动生成Agent后端服务
完整版 - 真实代码生成和执行
基于训练集nlp.py模板
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import uuid
import re
import os
import sys
import subprocess
import textwrap
from datetime import datetime
from typing import List, Dict, Any, Optional

app = Flask(__name__)
CORS(app)

# ============================================================
# NLP处理器 - 解析临床查询条件
# ============================================================
class NLPProcessor:
    """解析自然语言临床查询条件"""

    def __init__(self):
        self.query_patterns = {
            "age": {
                "patterns": [
                    r'年龄\s*[<＜]\s*(\d+)\s*岁',
                    r'年龄\s*小于\s*(\d+)\s*岁',
                    r'年龄\s*[>＞]\s*(\d+)\s*岁',
                    r'年龄\s*大于\s*(\d+)\s*岁',
                    r'年龄\s*(\d+)\s*[至\-~～]\s*(\d+)\s*岁',
                ],
                "keywords": ["年龄", "岁", "周岁", "年纪"]
            },
            "smoking": {
                "patterns": [
                    r'每日吸烟\s*[>＞]\s*(\d+)\s*支',
                    r'每天吸烟\s*[>＞]\s*(\d+)\s*支',
                    r'吸烟\s*[>＞]\s*(\d+)\s*支',
                    r'不吸烟',
                    r'吸烟者'
                ],
                "keywords": ["吸烟", "抽烟", "烟", "支"]
            },
            "surgery": {
                "patterns": [
                    r'肛门手术',
                    r'痔.*手术',
                    r'手术.*肛门',
                    r'瘘管.*切除',
                    r'手术患者',
                    r'接受.*手术'
                ],
                "keywords": ["手术", "切除", "治疗", "术"]
            },
            "symptom": {
                "patterns": [
                    r'咳嗽', r'发热', r'头痛', r'腹痛', r'胸痛', r'呼吸困难', r'呕吐', r'腹泻'
                ],
                "keywords": ["症状", "主诉", "现病史"]
            },
            "diagnosis": {
                "patterns": [
                    r'高血压', r'糖尿病', r'冠心病', r'肺炎', r'结核', r'肿瘤', r'诊断'
                ],
                "keywords": ["诊断", "确诊", "患有", "疾病"]
            }
        }

    def parse_clinical_query(self, query: str) -> Dict[str, Any]:
        """解析查询条件"""
        query = query.strip()
        query_type, confidence = self._detect_query_type(query)
        condition = self._extract_condition(query_type, query)
        return {
            "type": query_type,
            "condition": condition,
            "confidence": confidence,
            "original_query": query
        }

    def _detect_query_type(self, query: str) -> tuple:
        """检测查询类型"""
        scores = {}
        for qtype, config in self.query_patterns.items():
            score = 0.0
            keywords = config["keywords"]
            keyword_matches = sum(1 for k in keywords if k in query)
            keyword_score = min(keyword_matches * 0.3, 1.0)

            patterns = config["patterns"]
            for pattern in patterns:
                if re.search(pattern, query):
                    score = 0.7
                    break

            score = keyword_score + (0.7 if score == 0.7 else 0)
            scores[qtype] = score

        if not scores:
            return "unknown", 0.0

        best_type = max(scores, key=scores.get)
        return best_type, scores[best_type]

    def _extract_condition(self, query_type: str, query: str) -> Dict[str, Any]:
        """提取具体条件"""
        condition = {"type": query_type}

        if query_type == "age":
            less_match = re.search(r'年龄\s*[<＜]\s*(\d+)\s*岁', query)
            if less_match:
                condition["operator"] = "<"
                condition["threshold"] = int(less_match.group(1))
                return condition

            greater_match = re.search(r'年龄\s*[>＞]\s*(\d+)\s*岁', query)
            if greater_match:
                condition["operator"] = ">"
                condition["threshold"] = int(greater_match.group(1))
                return condition

            range_match = re.search(r'年龄\s*(\d+)\s*[至\-~～]\s*(\d+)\s*岁', query)
            if range_match:
                condition["operator"] = "range"
                condition["min"] = int(range_match.group(1))
                condition["max"] = int(range_match.group(2))
                return condition

            condition["operator"] = "<"
            condition["threshold"] = 75
            return condition

        elif query_type == "smoking":
            match = re.search(r'每日?吸烟\s*[>＞]\s*(\d+)\s*支', query)
            if match:
                condition["threshold"] = int(match.group(1))
                condition["operator"] = ">"
            else:
                condition["threshold"] = 5
                condition["operator"] = ">"
            return condition

        elif query_type == "surgery":
            if "肛门" in query or "肛" in query:
                condition["surgery_type"] = "肛门手术"
            else:
                condition["surgery_type"] = "手术"
            return condition

        elif query_type == "symptom":
            symptom_keywords = ["咳嗽", "发热", "头痛", "腹痛", "胸痛", "呼吸困难"]
            for kw in symptom_keywords:
                if kw in query:
                    condition["symptom"] = kw
                    return condition
            condition["symptom"] = "症状"
            return condition

        elif query_type == "diagnosis":
            diag_keywords = ["高血压", "糖尿病", "冠心病", "肺炎", "结核", "肿瘤"]
            for kw in diag_keywords:
                if kw in query:
                    condition["diagnosis"] = kw
                    return condition
            condition["diagnosis"] = "诊断"
            return condition

        return condition


# ============================================================
# 代码生成器 - 生成真实NLP代码
# ============================================================
class CodeGenerator:
    """生成NLP处理代码"""

    def generate_code(self, query_type: str, condition: Dict[str, Any]) -> str:
        """根据查询类型生成代码"""
        if query_type == "age":
            return self._generate_age_code(condition)
        elif query_type == "smoking":
            return self._generate_smoking_code(condition)
        elif query_type == "surgery":
            return self._generate_surgery_code(condition)
        elif query_type == "symptom":
            return self._generate_symptom_code(condition)
        elif query_type == "diagnosis":
            return self._generate_diagnosis_code(condition)
        else:
            return self._generate_generic_code(condition)

    def _generate_age_code(self, condition: Dict[str, Any]) -> str:
        operator = condition.get("operator", "<")
        threshold = condition.get("threshold", 75)

        return f'''# -*- coding: utf-8 -*-
# 年龄筛选NLP代码
# 筛选条件: 年龄{operator}{threshold}岁
import re
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
import json

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu4"):
        self.fhir_api_base = fhir_api_base
        self.age_threshold = {threshold}
        self.operator = "{operator}"
        self.age_patterns = [
            r"年龄\\s*(\d+)\\s*岁",
            r"(\\d+)\\s*岁",
            r"年龄[:：]\\s*(\d+)",
            r"(\\d+)周岁"
        ]

    def _extract_age(self, text: str) -> Optional[int]:
        for pattern in self.age_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    age = int(match.group(1))
                    if 0 <= age <= 150:
                        return age
                except:
                    continue
        return None

    def _check_criterion(self, age: int) -> bool:
        if self.operator == "<":
            return age < self.age_threshold
        elif self.operator == ">":
            return age > self.age_threshold
        elif self.operator == "<=":
            return age <= self.age_threshold
        elif self.operator == ">=":
            return age >= self.age_threshold
        return False

    def parse_clinical_text_to_fhir_bundle(
        self, 
        patient_id: str, 
        case_reports: List[Dict[str, str]], 
        ai_algorithm_type: str = "nlp"
    ) -> Dict[str, Any]:
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            topic = report.get("topic", "")
            
            age = self._extract_age(text)
            if age is not None:
                meets = self._check_criterion(age)
                
                observation = {{
                    "resourceType": "Observation",
                    "id": str(uuid.uuid4()),
                    "meta": {{
                        "profile": ["http://localhost:3456/api/terminology/Profile/cnwqk885-ResearchSubject"]
                    }},
                    "text": {{
                        "status": "generated",
                        "div": f"<div>年龄: {{age}}岁, 符合条件: {{'是' if meets else '否'}}, 来源: {{topic}}</div>"
                    }},
                    "status": "final",
                    "code": {{
                        "coding": [{{
                            "system": "http://loinc.org",
                            "code": "30525-0",
                            "display": "年龄"
                        }}]
                    }},
                    "subject": {{"reference": f"Patient/{{patient_id}}"}},
                    "effectiveDateTime": timestamp,
                    "valueQuantity": {{
                        "value": age,
                        "unit": "岁",
                        "system": "http://unitsofmeasure.org",
                        "code": "a"
                    }},
                    "interpretation": [{{
                        "coding": [{{
                            "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                            "code": "POS" if meets else "NEG",
                            "display": "阳性" if meets else "阴性"
                        }}]
                    }}]
                }}
                
                entries.append({{
                    "resource": observation,
                    "request": {{"method": "POST", "url": "Observation"}}
                }})
        
        return {{
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }}

if __name__ == "__main__":
    generator = FHIRResourceBundleGenerator()
    bundle = generator.parse_clinical_text_to_fhir_bundle(
        "test-patient-123",
        [
            {{"text": "患者男性，65岁，因反复咳嗽入院。", "timestamp": "2023-10-15T08:30:00Z", "topic": "主诉"}},
            {{"text": "患者80岁，有高血压病史。", "timestamp": "2023-10-15T09:00:00Z", "topic": "既往史"}}
        ]
    )
    print(json.dumps(bundle, ensure_ascii=False, indent=2))
'''

    def _generate_smoking_code(self, condition: Dict[str, Any]) -> str:
        threshold = condition.get("threshold", 5)

        return f'''# -*- coding: utf-8 -*-
# 吸烟状态筛选NLP代码
# 筛选条件: 每日吸烟>{threshold}支
import re
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
import json

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu4"):
        self.fhir_api_base = fhir_api_base
        self.cigarette_threshold = {threshold}
        
        self.non_smoker_patterns = [r'不吸烟', r'从未吸烟', r'无吸烟史', r'没有吸烟', r'不抽烟', r'否认吸烟史']
        self.former_smoker_patterns = [r'戒烟', r'曾吸烟', r'过去吸烟', r'以前吸烟']
        self.current_smoker_patterns = [r'吸烟', r'抽烟', r'吸咽', r'吸烟史']
        self.negation_patterns = [r'无', r'否', r'否认', r'未', r'没有', r'不', r'从未', r'没']

    def _check_negation(self, text: str, start_index: int, window_size: int = 10) -> bool:
        window_start = max(0, start_index - window_size)
        preceding_text = text[window_start:start_index]
        for pattern in self.negation_patterns:
            if re.search(pattern, preceding_text):
                return True
        return False

    def _determine_smoking_status(self, text: str):
        for pattern in self.non_smoker_patterns:
            if re.search(pattern, text):
                return 'non_smoker'
        
        for pattern in self.former_smoker_patterns:
            matches = list(re.finditer(pattern, text))
            for match in matches:
                if not self._check_negation(text, match.start()):
                    return 'former_smoker'
        
        for pattern in self.current_smoker_patterns:
            matches = list(re.finditer(pattern, text))
            for match in matches:
                if not self._check_negation(text, match.start()):
                    return 'current_smoker'
        
        return None

    def _extract_cigarettes(self, text: str) -> int:
        patterns = [r"吸烟\\s*(\\d+)\\s*支/天", r"每天吸烟\\s*(\\d+)\\s*支", r"(\\d+)\\s*支/天"]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return int(match.group(1))
        return 0

    def parse_clinical_text_to_fhir_bundle(
        self, 
        patient_id: str, 
        case_reports: List[Dict[str, str]], 
        ai_algorithm_type: str = "nlp"
    ) -> Dict[str, Any]:
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            topic = report.get("topic", "")
            
            status = self._determine_smoking_status(text)
            cigarettes = self._extract_cigarettes(text)
            
            if status:
                is_smoker = status == 'current_smoker'
                meets = is_smoker and cigarettes > self.cigarette_threshold
                
                status_map = {{
                    'non_smoker': {{'code': 'non_smoker', 'display': '不吸烟'}},
                    'former_smoker': {{'code': 'former_smoker', 'display': '以前吸烟'}},
                    'current_smoker': {{'code': 'current_smoker', 'display': '当前吸烟'}}
                }}
                info = status_map.get(status, status_map['current_smoker'])
                
                observation = {{
                    "resourceType": "Observation",
                    "id": str(uuid.uuid4()),
                    "meta": {{
                        "profile": ["http://localhost:3456/api/terminology/Profile/cnwqk815-SmokingStatusProfile"]
                    }},
                    "text": {{
                        "status": "generated",
                        "div": f"<div>吸烟状态: {{info['display']}}, 每日{{cigarettes}}支, 符合条件: {{'是' if meets else '否'}}</div>"
                    }},
                    "status": "final",
                    "code": {{
                        "coding": [{{
                            "system": "http://loinc.org",
                            "code": "72166-2",
                            "display": "吸烟状态"
                        }}]
                    }},
                    "subject": {{"reference": f"Patient/{{patient_id}}"}},
                    "effectiveDateTime": timestamp,
                    "valueCodeableConcept": {{
                        "coding": [{{
                            "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk815-SmokingStatusCodeSystem",
                            "code": info['code'],
                            "display": info['display']
                        }}]
                    }},
                    "interpretation": [{{
                        "coding": [{{
                            "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                            "code": "POS" if meets else "NEG",
                            "display": "阳性" if meets else "阴性"
                        }}]
                    }}]
                }}
                
                entries.append({{
                    "resource": observation,
                    "request": {{"method": "POST", "url": "Observation"}}
                }})
        
        return {{
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }}

if __name__ == "__main__":
    generator = FHIRResourceBundleGenerator()
    bundle = generator.parse_clinical_text_to_fhir_bundle(
        "test-patient-123",
        [
            {{"text": "患者吸烟20支/天，已有10年吸烟史。", "timestamp": "2023-10-15T08:30:00Z", "topic": "生活习惯"}},
            {{"text": "患者不吸烟。", "timestamp": "2023-10-15T09:00:00Z", "topic": "吸烟史"}}
        ]
    )
    print(json.dumps(bundle, ensure_ascii=False, indent=2))
'''

    def _generate_surgery_code(self, condition: Dict[str, Any]) -> str:
        surgery_type = condition.get("surgery_type", "手术")

        return f'''# -*- coding: utf-8 -*-
# 手术筛选NLP代码
# 筛选条件: {surgery_type}患者
import re
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
import json

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu4"):
        self.fhir_api_base = fhir_api_base
        self.surgery_type = "{surgery_type}"
        
        self.surgery_keywords = ["手术", "切除术", "治疗", "术", "外科", "开刀"]
        self.anus_keywords = ["肛门", "肛", "痔", "瘘", "肛周", "直肠"]

    def _check_surgery(self, text: str) -> bool:
        for keyword in self.surgery_keywords:
            if keyword in text:
                if self.surgery_type == "肛门手术":
                    if any(k in text for k in self.anus_keywords):
                        return True
                else:
                    return True
        return False

    def parse_clinical_text_to_fhir_bundle(
        self, 
        patient_id: str, 
        case_reports: List[Dict[str, str]], 
        ai_algorithm_type: str = "nlp"
    ) -> Dict[str, Any]:
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            topic = report.get("topic", "")
            
            has_surgery = self._check_surgery(text)
            
            observation = {{
                "resourceType": "Observation",
                "id": str(uuid.uuid4()),
                "text": {{
                    "status": "generated",
                    "div": f"<div>手术: {{'有' if has_surgery else '无'}}, 来源: {{topic}}</div>"
                }},
                "status": "final",
                "code": {{
                    "coding": [{{
                        "system": "http://loinc.org",
                        "code": "11301002",
                        "display": "手术"
                    }}]
                }},
                "subject": {{"reference": f"Patient/{{patient_id}}"}},
                "effectiveDateTime": timestamp,
                "valueBoolean": has_surgery,
                "interpretation": [{{
                    "coding": [{{
                        "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                        "code": "POS" if has_surgery else "NEG",
                        "display": "阳性" if has_surgery else "阴性"
                    }}]
                }}]
            }}
            
            entries.append({{
                "resource": observation,
                "request": {{"method": "POST", "url": "Observation"}}
            }})
        
        return {{
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }}

if __name__ == "__main__":
    generator = FHIRResourceBundleGenerator()
    bundle = generator.parse_clinical_text_to_fhir_bundle(
        "test-patient-123",
        [
            {{"text": "患者因痔疮行手术治疗。", "timestamp": "2023-10-15T08:30:00Z", "topic": "手术史"}},
            {{"text": "患者接受肛门瘘管切除术。", "timestamp": "2023-10-15T09:00:00Z", "topic": "治疗记录"}},
            {{"text": "患者有高血压病史。", "timestamp": "2023-10-15T10:00:00Z", "topic": "既往史"}}
        ]
    )
    print(json.dumps(bundle, ensure_ascii=False, indent=2))
'''

    def _generate_symptom_code(self, condition: Dict[str, Any]) -> str:
        symptom = condition.get("symptom", "症状")

        return f'''# -*- coding: utf-8 -*-
# 症状筛选NLP代码
# 筛选条件: {symptom}
import re
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
import json

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu4"):
        self.fhir_api_base = fhir_api_base
        self.symptom = "{symptom}"
        
        self.symptom_keywords = [
            "咳嗽", "发热", "头痛", "腹痛", "胸痛", "呼吸困难",
            "呕吐", "腹泻", "头晕", "乏力", "失眠", "食欲不振"
        ]
        self.negation_keywords = ["无", "不", "未", "否", "没有", "否认"]

    def _check_symptom(self, text: str) -> bool:
        for keyword in self.symptom_keywords:
            if keyword in text:
                index = text.find(keyword)
                window_start = max(0, index - 15)
                window = text[window_start:index]
                if any(neg in window for neg in self.negation_keywords):
                    return False
                return True
        return False

    def parse_clinical_text_to_fhir_bundle(
        self, 
        patient_id: str, 
        case_reports: List[Dict[str, str]], 
        ai_algorithm_type: str = "nlp"
    ) -> Dict[str, Any]:
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            topic = report.get("topic", "")
            
            has_symptom = self._check_symptom(text)
            
            observation = {{
                "resourceType": "Observation",
                "id": str(uuid.uuid4()),
                "text": {{
                    "status": "generated",
                    "div": f"<div>症状: {{'有' if has_symptom else '无'}}, 来源: {{topic}}</div>"
                }},
                "status": "final",
                "code": {{
                    "coding": [{{
                        "system": "http://loinc.org",
                        "code": "11488-0",
                        "display": "主诉"
                    }}]
                }},
                "subject": {{"reference": f"Patient/{{patient_id}}"}},
                "effectiveDateTime": timestamp,
                "valueBoolean": has_symptom,
                "interpretation": [{{
                    "coding": [{{
                        "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                        "code": "POS" if has_symptom else "NEG",
                        "display": "阳性" if has_symptom else "阴性"
                    }}]
                }}]
            }}
            
            entries.append({{
                "resource": observation,
                "request": {{"method": "POST", "url": "Observation"}}
            }})
        
        return {{
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }}

if __name__ == "__main__":
    generator = FHIRResourceBundleGenerator()
    bundle = generator.parse_clinical_text_to_fhir_bundle(
        "test-patient-123",
        [
            {{"text": "患者持续咳嗽2周。", "timestamp": "2023-10-15T08:30:00Z", "topic": "主诉"}},
            {{"text": "患者无咳嗽咳痰。", "timestamp": "2023-10-15T09:00:00Z", "topic": "现病史"}}
        ]
    )
    print(json.dumps(bundle, ensure_ascii=False, indent=2))
'''

    def _generate_diagnosis_code(self, condition: Dict[str, Any]) -> str:
        diagnosis = condition.get("diagnosis", "诊断")

        return f'''# -*- coding: utf-8 -*-
# 诊断筛选NLP代码
# 筛选条件: {diagnosis}
import re
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
import json

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu4"):
        self.fhir_api_base = fhir_api_base
        self.diagnosis = "{diagnosis}"
        
        self.diagnosis_keywords = {{
            "高血压": "http://snomed.info/sct|38341003",
            "糖尿病": "http://snomed.info/sct|44054006",
            "冠心病": "http://snomed.info/sct|194828000",
            "肺炎": "http://snomed.info/sct|233604007",
            "结核": "http://snomed.info/sct|76207009",
            "肿瘤": "http://snomed.info/sct|363358000"
        }}
        self.negation_keywords = ["无", "不", "未", "否", "没有", "否认", "排除"]

    def _check_diagnosis(self, text: str) -> tuple:
        for disease, code in self.diagnosis_keywords.items():
            if disease in text:
                index = text.find(disease)
                window_start = max(0, index - 15)
                window = text[window_start:index]
                if any(neg in window for neg in self.negation_keywords):
                    return False, None
                return True, disease
        return False, None

    def parse_clinical_text_to_fhir_bundle(
        self, 
        patient_id: str, 
        case_reports: List[Dict[str, str]], 
        ai_algorithm_type: str = "nlp"
    ) -> Dict[str, Any]:
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            topic = report.get("topic", "")
            
            has_diagnosis, disease = self._check_diagnosis(text)
            
            if has_diagnosis and disease:
                code_info = self.diagnosis_keywords[disease].split("|")
                
                observation = {{
                    "resourceType": "Observation",
                    "id": str(uuid.uuid4()),
                    "text": {{
                        "status": "generated",
                        "div": f"<div>诊断: {{disease}}, 来源: {{topic}}</div>"
                    }},
                    "status": "final",
                    "code": {{
                        "coding": [{{
                            "system": "http://loinc.org",
                            "code": "11488-4",
                            "display": "诊断"
                        }}]
                    }},
                    "subject": {{"reference": f"Patient/{{patient_id}}"}},
                    "effectiveDateTime": timestamp,
                    "valueCodeableConcept": {{
                        "coding": [{{
                            "system": code_info[0],
                            "code": code_info[1],
                            "display": disease
                        }}]
                    }},
                    "interpretation": [{{
                        "coding": [{{
                            "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                            "code": "POS",
                            "display": "阳性"
                        }}]
                    }}]
                }}
                
                entries.append({{
                    "resource": observation,
                    "request": {{"method": "POST", "url": "Observation"}}
                }})
        
        return {{
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }}

if __name__ == "__main__":
    generator = FHIRResourceBundleGenerator()
    bundle = generator.parse_clinical_text_to_fhir_bundle(
        "test-patient-123",
        [
            {{"text": "患者有高血压病史10年。", "timestamp": "2023-10-15T08:30:00Z", "topic": "既往史"}},
            {{"text": "患者诊断为2型糖尿病。", "timestamp": "2023-10-15T09:00:00Z", "topic": "诊断"}}
        ]
    )
    print(json.dumps(bundle, ensure_ascii=False, indent=2))
'''

    def _generate_generic_code(self, condition: Dict[str, Any]) -> str:
        return '''# -*- coding: utf-8 -*-
# 通用NLP代码
import re
import uuid
from datetime import datetime
from typing import List, Dict, Any
import json

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu4"):
        self.fhir_api_base = fhir_api_base

    def parse_clinical_text_to_fhir_bundle(
        self, 
        patient_id: str, 
        case_reports: List[Dict[str, str]], 
        ai_algorithm_type: str = "nlp"
    ) -> Dict[str, Any]:
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            topic = report.get("topic", "")
            
            observation = {
                "resourceType": "Observation",
                "id": str(uuid.uuid4()),
                "text": {
                    "status": "generated",
                    "div": f"<div>来源: {topic}</div>"
                },
                "status": "final",
                "code": {
                    "coding": [{
                        "system": "http://loinc.org",
                        "code": "11502-2",
                        "display": "临床记录"
                    }]
                },
                "subject": {"reference": f"Patient/{patient_id}"},
                "effectiveDateTime": timestamp,
                "valueString": text[:100] if len(text) > 100 else text
            }
            
            entries.append({
                "resource": observation,
                "request": {"method": "POST", "url": "Observation"}
            })
        
        return {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }

if __name__ == "__main__":
    generator = FHIRResourceBundleGenerator()
    bundle = generator.parse_clinical_text_to_fhir_bundle("test-patient-123", [])
    print(json.dumps(bundle, ensure_ascii=False, indent=2))
'''


# ============================================================
# 代码执行器
# ============================================================
class CodeExecutor:
    """执行生成的NLP代码"""

    def execute(self, code: str, case_reports: List[Dict], patient_id: str = "test-patient-123") -> Dict[str, Any]:
        """执行代码并返回结果"""
        try:
            import json as json_module

            wrapper_code = f'''
import json as json_module
import sys

{code}

generator = FHIRResourceBundleGenerator()
bundle = generator.parse_clinical_text_to_fhir_bundle(
    "{patient_id}",
    json_module.loads(\'\'\'{json_module.dumps(case_reports)}\'\'\')
)
print(json_module.dumps(bundle, ensure_ascii=False))
'''

            result = subprocess.run(
                [sys.executable, "-c", wrapper_code],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=os.getcwd()
            )

            if result.returncode == 0:
                try:
                    bundle = json_module.loads(result.stdout.strip())
                    return {
                        "success": True,
                        "bundle": bundle,
                        "output": result.stdout
                    }
                except json_module.JSONDecodeError as e:
                    return {
                        "success": False,
                        "error": f"JSON解析失败: {str(e)}",
                        "output": result.stdout,
                        "stderr": result.stderr
                    }
            else:
                return {
                    "success": False,
                    "error": f"执行失败 (代码 {result.returncode})",
                    "stderr": result.stderr,
                    "output": result.stdout
                }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "代码执行超时 (30秒)"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"执行异常: {str(e)}"
            }


# ============================================================
# Flask应用
# ============================================================
nlp_processor = NLPProcessor()
code_generator = CodeGenerator()
code_executor = CodeExecutor()

TEST_DATA = {
    "age": [
        {"text": "患者男性，65岁，因反复咳嗽、咳痰10年入院。", "timestamp": "2023-10-15T08:30:00Z", "topic": "主诉"},
        {"text": "患者基本信息：年龄68岁，性别男。", "timestamp": "2023-10-15T09:00:00Z", "topic": "基本信息"},
        {"text": "患者80岁，有高血压病史。", "timestamp": "2023-10-15T10:00:00Z", "topic": "既往史"}
    ],
    "smoking": [
        {"text": "患者吸烟20支/天，已有10年吸烟史。", "timestamp": "2023-10-15T08:30:00Z", "topic": "生活习惯"},
        {"text": "患者自述每日吸烟15支。", "timestamp": "2023-10-15T09:00:00Z", "topic": "个人史"},
        {"text": "患者不吸烟。", "timestamp": "2023-10-15T10:00:00Z", "topic": "吸烟史"}
    ],
    "surgery": [
        {"text": "患者因痔疮行手术治疗。", "timestamp": "2023-10-15T08:30:00Z", "topic": "手术史"},
        {"text": "患者接受肛门瘘管切除术。", "timestamp": "2023-10-15T09:00:00Z", "topic": "治疗记录"},
        {"text": "患者有高血压病史。", "timestamp": "2023-10-15T10:00:00Z", "topic": "既往史"}
    ],
    "symptom": [
        {"text": "患者持续咳嗽2周。", "timestamp": "2023-10-15T08:30:00Z", "topic": "主诉"},
        {"text": "患者无咳嗽咳痰。", "timestamp": "2023-10-15T09:00:00Z", "topic": "现病史"},
        {"text": "患者发热3天。", "timestamp": "2023-10-15T10:00:00Z", "topic": "主诉"}
    ],
    "diagnosis": [
        {"text": "患者有高血压病史10年。", "timestamp": "2023-10-15T08:30:00Z", "topic": "既往史"},
        {"text": "患者诊断为2型糖尿病。", "timestamp": "2023-10-15T09:00:00Z", "topic": "诊断"}
    ]
}


@app.route('/')
def index():
    return jsonify({
        "status": "running",
        "service": "医学NLP代码自动生成Agent后端",
        "version": "3.0.0",
        "endpoints": {
            "/api/health": "健康检查",
            "/api/generate-code": "生成NLP代码",
            "/api/execute-code": "执行代码",
            "/api/test-examples": "测试示例"
        }
    })


@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "medical-nlp-agent-v3"
    })


@app.route('/api/generate-code', methods=['POST'])
def generate_code():
    """生成NLP代码"""
    try:
        data = request.get_json() or {}
        clinical_query = data.get('clinical_query', '').strip()
        problem_type = data.get('problem_type')
        emr_data = data.get('emr_data', [])

        if not clinical_query:
            return jsonify({"error": "临床查询条件不能为空", "success": False}), 400

        parsed = nlp_processor.parse_clinical_query(clinical_query)
        query_type = parsed["type"]
        condition = parsed["condition"]

        if problem_type and problem_type != "auto":
            query_type = problem_type

        code = code_generator.generate_code(query_type, condition)
        code_id = str(uuid.uuid4())

        return jsonify({
            "success": True,
            "code_id": code_id,
            "code": code,
            "metadata": {
                "query_type": query_type,
                "condition": condition,
                "clinical_query": clinical_query,
                "generated_at": datetime.now().isoformat(),
                "code_lines": len(code.split('\n'))
            },
            "message": "代码生成成功"
        })

    except Exception as e:
        return jsonify({
            "error": f"代码生成失败: {str(e)}",
            "success": False
        }), 500


@app.route('/api/execute-code', methods=['POST'])
def execute_code():
    """执行NLP代码"""
    try:
        data = request.get_json() or {}

        code = data.get('code')
        code_id = data.get('code_id')
        patient_id = data.get('patient_id', 'test-patient-123')
        case_reports = data.get('case_reports', [])

        if not code and not code_id:
            return jsonify({"error": "代码不能为空", "success": False}), 400

        if not case_reports:
            return jsonify({"error": "病历数据不能为空", "success": False}), 400

        if code_id and not code:
            return jsonify({
                "error": "请先调用 /api/generate-code 获取代码",
                "success": False
            }), 400

        result = code_executor.execute(code, case_reports, patient_id)

        if result["success"]:
            bundle = result["bundle"]
            total = bundle.get("total", 0)
            entries = bundle.get("entry", [])
            positive_count = len([
                e for e in entries
                if e.get("resource", {}).get("interpretation", [{}])[0].get("coding", [{}])[0].get("code") == "POS"
            ])

            return jsonify({
                "success": True,
                "result": bundle,
                "summary": {
                    "total_resources": total,
                    "positive_matches": positive_count,
                    "patient_id": patient_id
                },
                "message": f"找到 {positive_count} 名符合条件的患者"
            })
        else:
            return jsonify({
                "error": result.get("error", "执行失败"),
                "success": False,
                "details": result
            }), 500

    except Exception as e:
        return jsonify({
            "error": f"代码执行失败: {str(e)}",
            "success": False
        }), 500


@app.route('/api/test-examples', methods=['GET'])
def get_test_examples():
    """获取测试示例"""
    examples = {
        "age": {
            "query": "年龄＜75岁",
            "query_type": "age",
            "description": "年龄筛选",
            "test_data": TEST_DATA["age"]
        },
        "smoking": {
            "query": "每日吸烟＞5支",
            "query_type": "smoking",
            "description": "吸烟状态",
            "test_data": TEST_DATA["smoking"]
        },
        "surgery": {
            "query": "肛门手术患者",
            "query_type": "surgery",
            "description": "手术筛选",
            "test_data": TEST_DATA["surgery"]
        },
        "symptom": {
            "query": "咳嗽症状",
            "query_type": "symptom",
            "description": "症状筛选",
            "test_data": TEST_DATA["symptom"]
        },
        "diagnosis": {
            "query": "高血压",
            "query_type": "diagnosis",
            "description": "诊断筛选",
            "test_data": TEST_DATA["diagnosis"]
        }
    }

    return jsonify({
        "success": True,
        "examples": examples,
        "count": len(examples)
    })


if __name__ == '__main__':
    print("=" * 60)
    print("医学NLP代码自动生成Agent后端服务 v3.0")
    print("=" * 60)
    print("服务地址: http://localhost:5000")
    print("API端点:")
    print("  GET  /api/health        - 健康检查")
    print("  POST /api/generate-code  - 生成NLP代码")
    print("  POST /api/execute-code   - 执行代码")
    print("  GET  /api/test-examples  - 测试示例")
    print("=" * 60)

    app.run(host='0.0.0.0', port=5000, debug=True)