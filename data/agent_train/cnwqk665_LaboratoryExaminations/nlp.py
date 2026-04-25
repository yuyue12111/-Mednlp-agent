# 2024-06-10 GPT-4o 本代码用于从临床文本中提取实验室检查信息并生成FHIR Bundle资源
# requirements: re, uuid, datetime, json

import re
import uuid
from datetime import datetime
import json

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        # 定义正则表达式模式用于提取实验室数值
        self.patterns = {
            'hemoglobin': re.compile(r'HB\s*[≥≥=]?\s*(\d+\.?\d*)\s*g/L', re.IGNORECASE),
            'anc': re.compile(r'ANC\s*[≥≥=]?\s*(\d+\.?\d*)\s*×?10\^?9/L', re.IGNORECASE),
            'plt': re.compile(r'PLT\s*[≥≥=]?\s*(\d+\.?\d*)\s*×?10\^?9/L', re.IGNORECASE)
        }
        # 否定词列表
        self.negation_terms = ['无', '否', '否认', '未', '不', '没有', '未见']
        
    def contains_negation(self, text, window_size=10):
        """检查文本中是否包含否定词"""
        for term in self.negation_terms:
            if term in text:
                # 检查否定词前后的窗口范围内是否有实验室指标关键词
                words = text.split()
                for i, word in enumerate(words):
                    if term in word:
                        start = max(0, i - window_size)
                        end = min(len(words), i + window_size + 1)
                        context = ' '.join(words[start:end])
                        # 如果否定词附近有实验室指标关键词，返回True
                        if any(keyword in context for keyword in ['HB', '血红蛋白', 'ANC', '中性粒细胞', 'PLT', '血小板']):
                            return True
        return False
        
    def extract_lab_values(self, text):
        """从文本中提取实验室检查数值"""
        values = {}
        
        # 检查否定描述
        if self.contains_negation(text):
            return values
            
        # 提取血红蛋白值
        hemoglobin_match = self.patterns['hemoglobin'].search(text)
        if hemoglobin_match:
            values['hemoglobin'] = float(hemoglobin_match.group(1))
            
        # 提取中性粒细胞绝对值
        anc_match = self.patterns['anc'].search(text)
        if anc_match:
            values['anc'] = float(anc_match.group(1))
            
        # 提取血小板计数
        plt_match = self.patterns['plt'].search(text)
        if plt_match:
            values['plt'] = float(plt_match.group(1))
            
        return values
        
    def create_observation_resource(self, patient_id, timestamp, code_system, code, value, unit, profile_url, text_excerpt):
        """创建Observation资源"""
        observation_id = str(uuid.uuid1())
        
        return {
            "resourceType": "Observation",
            "id": observation_id,
            "meta": {
                "profile": [profile_url]
            },
            "text": {
                "status": "generated",
                "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\">文本摘录：{text_excerpt}</div>"
            },
            "status": "final",
            "code": {
                "coding": [{
                    "system": code_system,
                    "code": code,
                    "display": self.get_display_name(code)
                }]
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "effectiveDateTime": timestamp,
            "valueQuantity": {
                "value": value,
                "unit": unit,
                "code": unit,
                "system": "http://unitsofmeasure.org"
            }
        }
        
    def get_display_name(self, code):
        """根据LOINC代码获取显示名称"""
        display_names = {
            "718-7": "血红蛋白",
            "770-8": "中性粒细胞绝对值",
            "777-3": "血小板计数"
        }
        return display_names.get(code, "")
        
    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        """解析临床文本并生成FHIR Bundle"""
        bundle_entries = []
        
        for report in case_reports:
            timestamp = report.get("timestamp", "")
            topic = report.get("topic", "")
            text = report.get("text", "")
            
            # 只处理实验室检查相关的话题
            if topic not in ["实验室检查", "辅助检查"]:
                continue
                
            # 提取实验室数值
            lab_values = self.extract_lab_values(text)
            
            # 创建对应的Observation资源
            if "hemoglobin" in lab_values:
                observation = self.create_observation_resource(
                    patient_id=patient_id,
                    timestamp=timestamp,
                    code_system="http://loinc.org",
                    code="718-7",
                    value=lab_values["hemoglobin"],
                    unit="g/L",
                    profile_url="http://localhost:3456/api/terminology/Profile/cnwqk665-HemoglobinObservation",
                    text_excerpt=f"血红蛋白值: {lab_values['hemoglobin']} g/L"
                )
                bundle_entries.append({
                    "resource": observation,
                    "request": {
                        "method": "POST",
                        "url": "Observation"
                    }
                })
                
            if "anc" in lab_values:
                observation = self.create_observation_resource(
                    patient_id=patient_id,
                    timestamp=timestamp,
                    code_system="http://loinc.org",
                    code="770-8",
                    value=lab_values["anc"],
                    unit="10^9/L",
                    profile_url="http://localhost:3456/api/terminology/Profile/cnwqk665-ANCObservation",
                    text_excerpt=f"中性粒细胞绝对值: {lab_values['anc']} ×10^9/L"
                )
                bundle_entries.append({
                    "resource": observation,
                    "request": {
                        "method": "POST",
                        "url": "Observation"
                    }
                })
                
            if "plt" in lab_values:
                observation = self.create_observation_resource(
                    patient_id=patient_id,
                    timestamp=timestamp,
                    code_system="http://loinc.org",
                    code="777-3",
                    value=lab_values["plt"],
                    unit="10^9/L",
                    profile_url="http://localhost:3456/api/terminology/Profile/cnwqk665-PLTObservation",
                    text_excerpt=f"血小板计数: {lab_values['plt']} ×10^9/L"
                )
                bundle_entries.append({
                    "resource": observation,
                    "request": {
                        "method": "POST",
                        "url": "Observation"
                    }
                })
        
        # 创建Bundle资源
        fhir_bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(bundle_entries),
            "entry": bundle_entries
        }
        
        return fhir_bundle