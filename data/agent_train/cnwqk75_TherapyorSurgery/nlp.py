import uuid
import re
from typing import List, Dict, Any

# 定义映射字典
SURGERY_MAPPING = {
    "痔疮手术": ("ANS004", "痔切除术"),
    "痔切除术": ("ANS004", "痔切除术"),
    "肛门瘘管切除术": ("ANS001", "肛门瘘管切除术"),
    "肛门成形术": ("ANS002", "肛门成形术"),
    "肛门括约肌切开术": ("ANS003", "肛门括约肌切开术"),
    "肛门脓肿引流术": ("ANS005", "肛门脓肿引流术"),
    "肛瘘手术": ("ANS001", "肛门瘘管切除术"),
    "肛周脓肿手术": ("ANS005", "肛门脓肿引流术")
}

DISEASE_MAPPING = {
    "肛门息肉": ("K62.8", "肛门息肉"),
    "肛裂": ("K62.8", "肛裂"),
    "肛门狭窄": ("K62.8", "肛门狭窄"),
    "肛门失禁": ("K62.8", "肛门失禁"),
    "肛门脓肿": ("K62.8", "肛门脓肿"),
    "肛门瘘": ("K62.8", "肛门瘘"),
    "肛门出血": ("K62.5", "肛门出血"),
    "便血": ("K62.5", "肛门出血"),
    "肛周脓肿": ("K62.8", "肛门脓肿"),
    "肛门恶性肿瘤": ("C21.1", "肛门恶性肿瘤"),
    "肛管癌": ("C21.2", "肛管恶性肿瘤"),
    "肛门癌": ("C21.1", "肛门恶性肿瘤")
}

BODY_SITE_MAPPING = {
    "肛门": ("C21.0", "肛门"),
    "肛管": ("C21.2", "肛管"),
    "肛缘": ("C21.8", "肛缘"),
    "直肠肛门": ("C21.0", "直肠肛门")
}

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
    
    def _extract_entities(self, text: str) -> dict:
        """从中文临床文本中提取手术、疾病和身体部位信息"""
        results = {
            "surgeries": [],
            "diseases": [],
            "body_sites": []
        }
        
        # 提取手术信息
        for term, (code, display) in SURGERY_MAPPING.items():
            if term in text:
                results["surgeries"].append({
                    "code": code,
                    "display": display,
                    "text": term
                })
        
        # 提取疾病信息
        for term, (code, display) in DISEASE_MAPPING.items():
            if term in text:
                results["diseases"].append({
                    "code": code,
                    "display": display,
                    "text": term
                })
        
        # 提取身体部位信息
        for term, (code, display) in BODY_SITE_MAPPING.items():
            if term in text:
                results["body_sites"].append({
                    "code": code,
                    "display": display,
                    "text": term
                })
        
        return results
    
    def _create_procedure_resource(self, patient_id: str, report: dict, 
                                  surgery: dict, diseases: list) -> dict:
        """创建肛门手术Procedure资源"""
        # 默认身体部位为肛门
        body_site = {
            "coding": [{
                "system": "http://localhost:3456/api/terminology/CodeSystem/icdo3",
                "code": "C21.0",
                "display": "肛门"
            }],
            "text": "肛门"
        }
        
        # 如果提取到具体身体部位则使用
        if report.get("body_sites"):
            body_site = {
                "coding": [{
                    "system": "http://localhost:3456/api/terminology/CodeSystem/icdo3",
                    "code": report["body_sites"][0]["code"],
                    "display": report["body_sites"][0]["display"]
                }],
                "text": report["body_sites"][0]["text"]
            }
        
        # 构建疾病原因编码
        reason_codes = []
        for disease in diseases:
            reason_codes.append({
                "coding": [{
                    "system": "http://localhost:3456/api/terminology/CodeSystem/icd10",
                    "code": disease["code"],
                    "display": disease["display"]
                }],
                "text": disease["text"]
            })
        
        return {
            "resourceType": "Procedure",
            "id": str(uuid.uuid1()),
            "meta": {
                "profile": [
                    "http://localhost:3456/api/terminology/Profile/cnwqk75-anus-surgery-patient"
                ]
            },
            "status": "completed",
            "code": {
                "coding": [{
                    "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk75-anus-surgery-cs",
                    "code": surgery["code"],
                    "display": surgery["display"]
                }],
                "text": surgery["text"]
            },
            "bodySite": [body_site],
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "performedDateTime": report["timestamp"],
            "reasonCode": reason_codes,
            "note": [{
                "text": report["text"]
            }]
        }
    
    def _create_condition_resource(self, patient_id: str, report: dict, 
                                  disease: dict) -> dict:
        """创建肛门疾病Condition资源"""
        return {
            "resourceType": "Condition",
            "id": str(uuid.uuid1()),
            "meta": {
                "profile": [
                    "http://localhost:3456/api/terminology/Profile/cnwqk75-anus-disease-patient"
                ]
            },
            "clinicalStatus": {
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                    "code": "active",
                    "display": "现患"
                }]
            },
            "code": {
                "coding": [{
                    "system": "http://localhost:3456/api/terminology/CodeSystem/icd10",
                    "code": disease["code"],
                    "display": disease["display"]
                }],
                "text": disease["text"]
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "onsetDateTime": report["timestamp"],
            "note": [{
                "text": report["text"]
            }]
        }
    
    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        # 处理的主题类型
        relevant_topics = {
            "主诉", "症状与体征", "现病史 发病及诊治经过", 
            "既往史", "手术外伤史", "体格检查", "辅助检查"
        }
        
        resources = []
        
        for report in case_reports:
            # 只处理相关主题的报告
            if report["topic"] not in relevant_topics:
                continue
            
            # 提取实体信息
            extracted = self._extract_entities(report["text"])
            if not any(extracted.values()):  # 没有提取到任何信息
                continue
            
            # 添加提取结果到报告信息中
            processed_report = report.copy()
            processed_report.update(extracted)
            
            # 创建手术资源
            for surgery in processed_report["surgeries"]:
                procedure = self._create_procedure_resource(
                    patient_id, processed_report, surgery, processed_report["diseases"]
                )
                resources.append(procedure)
            
            # 创建疾病资源
            for disease in processed_report["diseases"]:
                condition = self._create_condition_resource(
                    patient_id, processed_report, disease
                )
                resources.append(condition)
        
        # 构建Bundle
        entries = []
        for resource in resources:
            entries.append({
                "resource": resource,
                "request": {
                    "method": "POST",
                    "url": resource["resourceType"]
                }
            })
        
        return {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }