import uuid
import re
from datetime import datetime

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        
        # 症状代码映射
        self.symptoms_mapping = {
            "heartburn": {
                "code": "heartburn",
                "display": "烧心",
                "keywords": ["烧心", "心口烧灼", "胸骨后烧灼", "胃灼热"]
            },
            "acid_regurgitation": {
                "code": "acid_regurgitation",
                "display": "泛酸",
                "keywords": ["泛酸", "反酸", "胃酸反流", "酸水"]
            },
            "retrosternal_burning_pain": {
                "code": "retrosternal_burning_pain",
                "display": "胸骨后灼痛",
                "keywords": ["胸骨后灼痛", "胸骨后疼痛", "胸骨后烧灼痛", "胸痛"]
            },
            "coughing_when_lying_down": {
                "code": "coughing_when_lying_down",
                "display": "平卧或睡眠时呛咳",
                "keywords": ["平卧呛咳", "睡眠呛咳", "卧位咳嗽", "躺下咳嗽", "夜间咳嗽"]
            },
            "throat_discomfort": {
                "code": "throat_discomfort",
                "display": "咽喉不适",
                "keywords": ["咽喉不适", "喉咙不适", "咽部异物感", "喉部不适", "咽痛"]
            }
        }
        
        # 否定词列表
        self.negation_terms = ["无", "没有", "未", "否认", "不", "从未", "从来没", "否", "未见", "排除"]
        
        # 症状编码系统URL
        self.symptoms_cs_url = "http://localhost:3456/api/terminology/CodeSystem/cnwqk595-gerd-symptoms-cs"
        self.icd10_url = "http://localhost:3456/api/terminology/CodeSystem/icd10"

    def check_negation(self, text, keyword, window_size=15):
        """
        检查关键词附近是否有否定词
        """
        # 找到所有关键词出现的位置
        positions = [m.start() for m in re.finditer(keyword, text)]
        
        for pos in positions:
            # 确定检查窗口
            start = max(0, pos - window_size)
            end = min(len(text), pos + len(keyword) + window_size)
            window_text = text[start:end]
            
            # 检查窗口中是否有否定词
            for negation in self.negation_terms:
                if negation in window_text:
                    return True
                    
        return False

    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        """
        从临床文本中提取GERD症状信息并生成FHIR Bundle
        """
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", "")
            topic = report.get("topic", "")
            
            # 只处理与症状相关的报告
            if topic not in ["症状与体征", "主诉", "现病史"]:
                continue
                
            # 检查每个症状
            for symptom_key, symptom_info in self.symptoms_mapping.items():
                symptom_found = False
                symptom_negated = False
                
                # 检查每个关键词
                for keyword in symptom_info["keywords"]:
                    if keyword in text:
                        symptom_found = True
                        if self.check_negation(text, keyword):
                            symptom_negated = True
                        else:
                            # 只要有一个关键词没有被否定，就认为症状存在
                            symptom_negated = False
                            break
                
                # 如果找到症状，创建Observation资源
                if symptom_found:
                    # 生成唯一ID
                    observation_id = str(uuid.uuid1())
                    
                    # 创建Observation资源
                    observation = {
                        "resourceType": "Observation",
                        "id": observation_id,
                        "meta": {
                            "profile": [
                                "http://localhost:3456/api/terminology/Profile/cnwqk595-gerd-symptoms-observation"
                            ]
                        },
                        "text": {
                            "status": "generated",
                            "div": f"从文本『{text}』中提取到症状『{symptom_info['display']}』，否定状态：{'是' if symptom_negated else '否'}"
                        },
                        "status": "final",
                        "code": {
                            "coding": [
                                {
                                    "system": self.symptoms_cs_url,
                                    "code": symptom_info["code"],
                                    "display": symptom_info["display"]
                                }
                            ],
                            "text": symptom_info["display"]
                        },
                        "subject": {
                            "reference": f"Patient/{patient_id}"
                        },
                        "effectiveDateTime": timestamp,
                        "valueBoolean": not symptom_negated
                    }
                    
                    # 如果是烧心症状，添加ICD-10编码
                    if symptom_key == "heartburn":
                        observation["code"]["coding"].append({
                            "system": self.icd10_url,
                            "code": "R12",
                            "display": "烧心"
                        })
                    
                    # 创建Bundle entry
                    entry = {
                        "resource": observation,
                        "request": {
                            "method": "POST",
                            "url": "Observation"
                        }
                    }
                    
                    entries.append(entry)
        
        # 创建Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }
        
        return bundle