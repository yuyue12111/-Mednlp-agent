# 2024-06-20 GPT-4o 从临床文本中提取肝硬化合并食管胃底静脉曲张破裂出血诊断信息并生成FHIR资源
import re
import uuid
from datetime import datetime

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base

    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        resources = []
        
        # 定义肝硬化和食管胃底静脉曲张破裂出血的关键词
        cirrhosis_keywords = ['肝硬化', '肝硬变', '肝脏硬化']
        variceal_bleeding_keywords = [
            '食管静脉曲张', '胃底静脉曲张', '食管胃底静脉曲张',
            '呕血', '黑便', '便血', '上消化道出血'
        ]
        
        # 定义否定词及其作用范围（前后字符数）
        negation_words = ['无', '否', '未', '没有', '否认', '未发现', '排除']
        negation_window = 30  # 否定词作用范围（字符数）
        
        for report in case_reports:
            text = report.get('text', '')
            timestamp = report.get('timestamp', '')
            topic = report.get('topic', '')
            
            # 检查肝硬化诊断
            cirrhosis_match = self._extract_condition(
                text, cirrhosis_keywords, negation_words, negation_window
            )
            
            if cirrhosis_match and not cirrhosis_match['negated']:
                condition = self._create_cirrhosis_condition(
                    patient_id, timestamp, text, cirrhosis_match
                )
                resources.append(condition)
            
            # 检查食管胃底静脉曲张破裂出血诊断
            bleeding_match = self._extract_condition(
                text, variceal_bleeding_keywords, negation_words, negation_window
            )
            
            if bleeding_match and not bleeding_match['negated']:
                condition = self._create_bleeding_condition(
                    patient_id, timestamp, text, bleeding_match
                )
                resources.append(condition)
        
        # 构建FHIR Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(resources),
            "entry": []
        }
        
        for resource in resources:
            entry = {
                "resource": resource,
                "request": {
                    "method": "POST",
                    "url": resource["resourceType"]
                }
            }
            bundle["entry"].append(entry)
            
        return bundle

    def _extract_condition(self, text, keywords, negation_words, window_size):
        """从文本中提取条件信息，包括否定状态"""
        for keyword in keywords:
            if keyword in text:
                # 查找关键词位置
                start_pos = text.find(keyword)
                end_pos = start_pos + len(keyword)
                
                # 检查否定词
                negated = False
                window_start = max(0, start_pos - window_size)
                window_end = min(len(text), end_pos + window_size)
                
                context = text[window_start:window_end]
                
                for negation in negation_words:
                    if negation in context:
                        negated = True
                        break
                
                return {
                    "keyword": keyword,
                    "negated": negated,
                    "context": context
                }
        
        return None

    def _create_cirrhosis_condition(self, patient_id, timestamp, original_text, match_info):
        """创建肝硬化Condition资源"""
        condition_id = str(uuid.uuid1())
        
        # 处理时间戳
        recorded_date = timestamp if timestamp else datetime.now().isoformat()
        
        return {
            "resourceType": "Condition",
            "id": condition_id,
            "meta": {
                "profile": [
                    "http://localhost:3456/api/terminology/Profile/cnwqk545-LiverCirrhosisConditionProfile"
                ]
            },
            "text": {
                "status": "generated",
                "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\">文本摘录：{original_text}</div>"
            },
            "clinicalStatus": {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                        "code": "active",
                        "display": "active"
                    }
                ]
            },
            "verificationStatus": {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                        "code": "confirmed",
                        "display": "confirmed"
                    }
                ]
            },
            "code": {
                "coding": [
                    {
                        "system": "http://localhost:3456/api/terminology/CodeSystem/icd10",
                        "code": "K74.6",
                        "display": "肝硬化"
                    }
                ],
                "text": "肝硬化"
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "recordedDate": recorded_date
        }

    def _create_bleeding_condition(self, patient_id, timestamp, original_text, match_info):
        """创建食管胃底静脉曲张破裂出血Condition资源"""
        condition_id = str(uuid.uuid1())
        
        # 处理时间戳
        recorded_date = timestamp if timestamp else datetime.now().isoformat()
        
        # 根据文本内容确定具体编码
        text = match_info["context"].lower()
        code = "I85.0"
        display = "食管静脉曲张伴出血"
        
        if "胃" in text and "食管" not in text:
            code = "I86.4"
            display = "胃静脉曲张"
        
        return {
            "resourceType": "Condition",
            "id": condition_id,
            "meta": {
                "profile": [
                    "http://localhost:3456/api/terminology/Profile/cnwqk545-EsophagogastricVaricealBleedingConditionProfile"
                ]
            },
            "text": {
                "status": "generated",
                "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\">文本摘录：{original_text}</div>"
            },
            "clinicalStatus": {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                        "code": "active",
                        "display": "active"
                    }
                ]
            },
            "verificationStatus": {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                        "code": "confirmed",
                        "display": "confirmed"
                    }
                ]
            },
            "code": {
                "coding": [
                    {
                        "system": "http://localhost:3456/api/terminology/CodeSystem/icd10",
                        "code": code,
                        "display": display
                    }
                ],
                "text": display
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "recordedDate": recorded_date
        }