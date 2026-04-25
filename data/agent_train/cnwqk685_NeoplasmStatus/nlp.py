# 2024-06-22 GPT-4o 本代码用于从临床文本中提取肿瘤占据全肝比例信息并生成FHIR Observation资源
# requirements: uuid, re, json
import uuid
import re
import json

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        self.negation_terms = ['无', '未', '否认', '没有', '不', '否', '未见']  # 否定词列表

    def contains_negation(self, text: str, pattern: str) -> bool:
        """
        检查文本中匹配模式附近是否有否定词
        """
        # 查找模式匹配的位置
        matches = list(re.finditer(pattern, text))
        if not matches:
            return False
        
        for match in matches:
            start_pos = match.start()
            end_pos = match.end()
            # 检查匹配前20个字符内是否有否定词
            window_start = max(0, start_pos - 20)
            window_text = text[window_start:end_pos]
            for term in self.negation_terms:
                if term in window_text:
                    return True
        return False

    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        """
        从临床文本中提取肿瘤占据全肝比例信息并生成FHIR Bundle
        """
        observations = []
        
        # 定义匹配模式
        pattern = r'癌肿占全肝\s*(\d+)\s*%'
        
        for report in case_reports:
            text = report.get('text', '')
            timestamp = report.get('timestamp', '')
            topic = report.get('topic', '')
            
            # 检查是否包含否定词
            if self.contains_negation(text, pattern):
                continue
                
            # 尝试匹配模式
            match = re.search(pattern, text)
            if match:
                value = float(match.group(1))
                
                # 构建Observation资源
                observation_id = str(uuid.uuid1())
                
                observation = {
                    "resourceType": "Observation",
                    "id": observation_id,
                    "meta": {
                        "profile": [
                            "http://localhost:3456/api/terminology/Profile/cnwqk685-neoplasm-status-observation"
                        ]
                    },
                    "text": {
                        "status": "generated",
                        "div": f"文本摘录：{text}。提取关键信息：癌肿占全肝{value}%。"
                    },
                    "status": "final",
                    "code": {
                        "coding": [
                            {
                                "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk685-tumor-occupation-percentage-cs",
                                "code": "tumor_occupation_percentage_of_liver",
                                "display": "肿瘤占据全肝比例"
                            }
                        ],
                        "text": "肿瘤占据全肝比例"
                    },
                    "subject": {
                        "reference": f"Patient/{patient_id}"
                    },
                    "effectiveDateTime": timestamp,
                    "valueQuantity": {
                        "value": value,
                        "unit": "%",
                        "system": "http://unitsofmeasure.org",
                        "code": "%"
                    },
                    "bodySite": {
                        "coding": [
                            {
                                "system": "http://loinc.org",
                                "code": "LP24860-9",
                                "display": "Liver"
                            }
                        ],
                        "text": "全肝"
                    }
                }
                
                observations.append(observation)
        
        # 构建Bundle
        entries = []
        for obs in observations:
            entry = {
                "resource": obs,
                "request": {
                    "method": "POST",
                    "url": "Observation"
                }
            }
            entries.append(entry)
        
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }
        
        return bundle