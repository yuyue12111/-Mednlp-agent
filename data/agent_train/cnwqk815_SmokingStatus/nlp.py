# 2024-06-20 GPT-4o 本代码用于从临床文本中提取吸烟状态信息并生成FHIR Bundle资源
import uuid
import re
import json
from datetime import datetime

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        # 定义吸烟状态模式
        self.non_smoker_patterns = [r'不吸烟', r'从未吸烟', r'无吸烟史', r'没有吸烟', r'不抽烟', r'无抽烟',r'否认吸烟史']
        self.former_smoker_patterns = [r'戒烟', r'曾吸烟', r'过去吸烟', r'以前吸烟', r'戒烟']
        self.current_smoker_patterns = [r'吸烟', r'抽烟', r'吸咽', r'吸烟史']
        # 否定词模式
        self.negation_patterns = [r'无', r'否', r'否认', r'未', r'没有', r'不', r'从未', r'没']

    def check_negation(self, text, start_index, window_size=10):
        """检查文本中指定位置前是否有否定词"""
        # 提取匹配位置前的文本窗口
        window_start = max(0, start_index - window_size)
        preceding_text = text[window_start:start_index]
        
        # 检查窗口中是否有否定词
        for pattern in self.negation_patterns:
            if re.search(pattern, preceding_text):
                return True
        return False

    def determine_smoking_status(self, text):
        """从文本中确定吸烟状态"""
        # 首先检查不吸烟模式
        for pattern in self.non_smoker_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                # 对于不吸烟模式，通常不需要检查否定词，因为模式本身已包含否定含义
                return 'non_smoker'
        
        # 检查以前吸烟模式
        for pattern in self.former_smoker_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                if not self.check_negation(text, match.start()):
                    return 'former_smoker'
        
        # 检查当前吸烟模式
        for pattern in self.current_smoker_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                if not self.check_negation(text, match.start()):
                    return 'current_smoker'
        
        return None

    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        """从临床文本中解析吸烟状态并生成FHIR Bundle"""
        # 初始化变量
        smoking_status = None
        effective_date_time = None
        source_text = ""
        
        # 遍历所有病例报告，查找吸烟状态信息
        for report in case_reports:
            text = report.get('text', '')
            timestamp = report.get('timestamp', '')
            
            # 确定吸烟状态
            status = self.determine_smoking_status(text)
            if status:
                smoking_status = status
                effective_date_time = timestamp if timestamp else datetime.now().isoformat()
                source_text = text
                break  # 找到第一个匹配即停止
        
        # 如果没有找到吸烟状态信息，返回空Bundle
        if not smoking_status:
            return {
                "resourceType": "Bundle",
                "type": "transaction",
                "total": 0,
                "entry": []
            }
        
        # 映射吸烟状态代码
        status_map = {
            'non_smoker': {'code': 'non_smoker', 'display': '不吸烟'},
            'former_smoker': {'code': 'former_smoker', 'display': '以前吸烟'},
            'current_smoker': {'code': 'current_smoker', 'display': '当前吸烟'}
        }
        
        status_info = status_map[smoking_status]
        
        # 生成Observation资源
        observation_id = str(uuid.uuid1())
        observation = {
            "resourceType": "Observation",
            "id": observation_id,
            "meta": {
                "profile": [
                    "http://localhost:3456/api/terminology/Profile/cnwqk815-SmokingStatusProfile"
                ]
            },
            "text": {
                "status": "generated",
                "div": f"文本摘录：{source_text[:100]}..."  # 截取前100个字符
            },
            "status": "final",
            "code": {
                "coding": [
                    {
                        "system": "http://loinc.org",
                        "code": "72166-2",
                        "display": "吸烟状态"
                    }
                ],
                "text": "吸烟状态"
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "effectiveDateTime": effective_date_time,
            "valueCodeableConcept": {
                "coding": [
                    {
                        "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk815-SmokingStatusCodeSystem",
                        "code": status_info['code'],
                        "display": status_info['display']
                    }
                ],
                "text": status_info['display']
            }
        }
        
        # 创建Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": 1,
            "entry": [
                {
                    "resource": observation,
                    "request": {
                        "method": "POST",
                        "url": "Observation"
                    }
                }
            ]
        }
        
        return bundle