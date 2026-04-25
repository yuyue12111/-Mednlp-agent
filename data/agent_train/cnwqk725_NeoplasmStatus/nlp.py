import re
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        # 定义关键词和否定词
        self.bladder_keywords = ["膀胱", "膀胱癌", "膀胱肿瘤"]
        self.urothelial_keywords = ["尿路上皮癌", "移行细胞癌"]
        self.t_stage_keywords = ["T2", "T3", "T4", "肌层浸润", "浸润肌层"]
        self.negation_words = ["无", "否认", "未", "排除", "不伴", "没有", "未见", "否"]
        
    def contains_negation(self, text: str, keyword: str, window_size: int = 5) -> bool:
        """检查关键词周围是否有否定词"""
        pattern = re.compile(re.escape(keyword))
        matches = pattern.finditer(text)
        
        for match in matches:
            start_pos = max(0, match.start() - window_size * 3)  # 中文每个字大约3个字符
            end_pos = min(len(text), match.end() + window_size * 3)
            
            context = text[start_pos:end_pos]
            
            for negation in self.negation_words:
                if negation in context:
                    # 检查否定词是否在关键词之前
                    negation_pos = context.find(negation)
                    keyword_pos = context.find(keyword)
                    if negation_pos < keyword_pos:
                        return True
        return False
    
    def extract_t_stage(self, text: str) -> Optional[str]:
        """提取T分期信息"""
        # 检查否定描述
        for keyword in self.t_stage_keywords:
            if self.contains_negation(text, keyword):
                continue
                
            if keyword in text:
                if "T2" in keyword or "肌层浸润" in keyword:
                    return "T2"
                elif "T3" in keyword:
                    return "T3"
                elif "T4" in keyword:
                    return "T4"
        return None
    
    def extract_diagnosis_info(self, text: str) -> Optional[Dict[str, Any]]:
        """从文本中提取诊断信息"""
        # 检查是否包含膀胱相关关键词且没有被否定
        has_bladder = False
        for keyword in self.bladder_keywords:
            if keyword in text and not self.contains_negation(text, keyword):
                has_bladder = True
                break
                
        if not has_bladder:
            return None
            
        # 检查是否包含尿路上皮癌相关关键词且没有被否定
        has_urothelial = False
        for keyword in self.urothelial_keywords:
            if keyword in text and not self.contains_negation(text, keyword):
                has_urothelial = True
                break
                
        if not has_urothelial:
            return None
            
        # 提取T分期
        t_stage = self.extract_t_stage(text)
        if not t_stage or t_stage not in ["T2", "T3", "T4"]:
            return None
            
        return {
            "bladder_mentioned": True,
            "urothelial_mentioned": True,
            "t_stage": t_stage,
            "source_text": text
        }
    
    def create_condition_resource(self, patient_id: str, diagnosis_info: Dict[str, Any], 
                                 timestamp: str) -> Dict[str, Any]:
        """创建Condition资源"""
        resource_id = str(uuid.uuid1())
        
        # 创建文本摘要
        text_excerpt = f"文本摘录：{diagnosis_info['source_text']}。提取信息：膀胱尿路上皮癌，{diagnosis_info['t_stage']}期。"
        
        # 创建Condition资源
        condition = {
            "resourceType": "Condition",
            "id": resource_id,
            "text": {
                "status": "generated",
                "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\">{text_excerpt}</div>"
            },
            "meta": {
                "profile": [
                    "http://localhost:3456/api/terminology/Profile/cnwqk725-NeoplasmStatusProfile"
                ]
            },
            "clinicalStatus": {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                        "code": "active",
                        "display": "活跃"
                    }
                ]
            },
            "verificationStatus": {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                        "code": "confirmed",
                        "display": "已确认"
                    }
                ]
            },
            "category": [
                {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/condition-category",
                            "code": "diagnosis",
                            "display": "诊断"
                        }
                    ]
                }
            ],
            "code": {
                "coding": [
                    {
                        "system": "http://localhost:3456/api/terminology/CodeSystem/icd10",
                        "code": "C67.9",
                        "display": "膀胱恶性肿瘤"
                    }
                ],
                "text": "膀胱尿路上皮癌"
            },
            "bodySite": [
                {
                    "coding": [
                        {
                            "system": "http://localhost:3456/api/terminology/CodeSystem/icdo3",
                            "code": "C67.9",
                            "display": "膀胱"
                        }
                    ],
                    "text": "膀胱"
                }
            ],
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "onsetDateTime": timestamp,
            "recordedDate": timestamp,
            "extension": [
                {
                    "url": "http://localhost:3456/api/terminology/Extension/cnwqk725-HistologyExtension",
                    "valueCodeableConcept": {
                        "coding": [
                            {
                                "system": "http://localhost:3456/api/terminology/CodeSystem/icdo3",
                                "code": "8120/3",
                                "display": "尿路上皮癌"
                            }
                        ],
                        "text": "尿路上皮癌"
                    }
                },
                {
                    "url": "http://localhost:3456/api/terminology/Extension/cnwqk725-TStageExtension",
                    "valueCodeableConcept": {
                        "coding": [
                            {
                                "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk725-TStageCS",
                                "code": diagnosis_info["t_stage"],
                                "display": f"{diagnosis_info['t_stage']}期"
                            }
                        ],
                        "text": f"{diagnosis_info['t_stage']}期"
                    }
                }
            ]
        }
        
        return condition
    
    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        """从临床文本中提取信息并生成FHIR Bundle"""
        # 存储所有符合条件的诊断信息
        valid_diagnoses = []
        
        # 处理每个病例报告
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", "")
            
            # 提取诊断信息
            diagnosis_info = self.extract_diagnosis_info(text)
            if diagnosis_info:
                valid_diagnoses.append({
                    "info": diagnosis_info,
                    "timestamp": timestamp
                })
        
        # 创建FHIR Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(valid_diagnoses),
            "entry": []
        }
        
        # 为每个有效诊断创建Condition资源
        for diagnosis in valid_diagnoses:
            condition_resource = self.create_condition_resource(
                patient_id, diagnosis["info"], diagnosis["timestamp"]
            )
            
            bundle["entry"].append({
                "resource": condition_resource,
                "request": {
                    "method": "POST",
                    "url": "Condition"
                }
            })
        
        return bundle