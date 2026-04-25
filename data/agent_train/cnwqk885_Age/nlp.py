# 2024-06-20 GPT-4o 从临床文本中提取年龄信息并生成符合FHIR标准的ResearchSubject资源
# requirements: re, uuid, datetime
import re
import uuid
from datetime import datetime

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        
    def extract_age_range(self, text):
        """
        从文本中提取年龄范围信息
        """
        # 定义年龄范围匹配模式
        patterns = [
            r'年龄\s*(\d+)\s*[至\-~～]\s*(\d+)\s*周岁',
            r'年龄\s*(\d+)\s*[至\-~～]\s*(\d+)\s*岁',
            r'年龄\s*(\d+)\s*[至\-~～]\s*(\d+)\s*',
            r'(\d+)\s*[至\-~～]\s*(\d+)\s*周岁',
            r'(\d+)\s*[至\-~～]\s*(\d+)\s*岁',
            r'年龄范围\s*(\d+)\s*[至\-~～]\s*(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                low_age = int(match.group(1))
                high_age = int(match.group(2))
                return low_age, high_age
                
        return None, None
        
    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        # 初始化FHIR Bundle
        fhir_bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": 0,
            "entry": []
        }
        
        # 提取年龄信息
        age_low, age_high = None, None
        
        for report in case_reports:
            text = report.get("text", "")
            low, high = self.extract_age_range(text)
            
            if low is not None and high is not None:
                age_low = low
                age_high = high
                # 记录找到年龄范围的文本
                age_text = text
                break
        
        # 如果没有找到年龄范围，使用默认值18-80
        if age_low is None or age_high is None:
            age_low = 18
            age_high = 80
            age_text = "未明确提及年龄范围，使用默认值18-80岁"
        
        # 创建ResearchSubject资源
        research_subject_id = str(uuid.uuid1())
        
        # 构建年龄范围扩展
        age_extension = {
            "url": "http://localhost:3456/api/terminology/Extension/cnwqk885-age-range-extension",
            "valueRange": {
                "low": {
                    "value": age_low,
                    "unit": "年",
                    "system": "http://unitsofmeasure.org",
                    "code": "a"
                },
                "high": {
                    "value": age_high,
                    "unit": "年",
                    "system": "http://unitsofmeasure.org",
                    "code": "a"
                }
            }
        }
        
        # 构建ResearchSubject资源
        research_subject = {
            "resourceType": "ResearchSubject",
            "id": research_subject_id,
            "meta": {
                "profile": [
                    "http://localhost:3456/api/terminology/Profile/cnwqk885-researchsubject-agerange"
                ]
            },
            "text": {
                "status": "generated",
                "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\">文本摘录: {age_text}</div>"
            },
            "extension": [age_extension],
            "status": "candidate",
            "study": {
                "reference": "ResearchStudy/example"  # 需要实际研究引用
            },
            "individual": {
                "reference": f"Patient/{patient_id}"
            }
        }
        
        # 添加到Bundle
        fhir_bundle["entry"].append({
            "resource": research_subject,
            "request": {
                "method": "POST",
                "url": "ResearchSubject"
            }
        })
        
        fhir_bundle["total"] = len(fhir_bundle["entry"])
        
        return fhir_bundle