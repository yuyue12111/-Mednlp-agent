#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FHIR Bundle生成器
生成符合HL7 FHIR R4标准的Bundle资源
"""

import uuid
from datetime import datetime
from typing import List, Dict, Any

class FHIRBundleGenerator:
    """FHIR Bundle生成器类"""
    
    def __init__(self):
        """初始化FHIR Bundle生成器"""
        pass
    
    def create_age_observation_bundle(self, patient_id: str, age_data: List[Dict]) -> Dict[str, Any]:
        """
        创建年龄Observation Bundle
        
        Args:
            patient_id: 患者ID
            age_data: 年龄数据列表，每个元素包含：
                - age: 年龄
                - text: 原始文本
                - timestamp: 时间戳
                - topic: 主题
                - meets_criterion: 是否符合条件
                - confidence: 置信度
                
        Returns:
            FHIR Bundle字典
        """
        entries = []
        
        for data in age_data:
            observation = self._create_age_observation(
                patient_id=patient_id,
                age=data["age"],
                text=data["text"],
                timestamp=data["timestamp"],
                topic=data.get("topic", ""),
                meets_criterion=data.get("meets_criterion", False),
                confidence=data.get("confidence", 0.0)
            )
            
            entries.append({
                "resource": observation,
                "request": {"method": "POST", "url": "Observation"}
            })
        
        return self._create_bundle(entries)
    
    def create_smoking_observation_bundle(self, patient_id: str, smoking_data: List[Dict]) -> Dict[str, Any]:
        """
        创建吸烟Observation Bundle
        
        Args:
            patient_id: 患者ID
            smoking_data: 吸烟数据列表，每个元素包含：
                - cigarettes_per_day: 每日吸烟量
                - is_smoker: 是否吸烟者
                - text: 原始文本
                - timestamp: 时间戳
                - topic: 主题
                - meets_criterion: 是否符合条件
                - confidence: 置信度
                
        Returns:
            FHIR Bundle字典
        """
        entries = []
        
        for data in smoking_data:
            observation = self._create_smoking_observation(
                patient_id=patient_id,
                cigarettes_per_day=data["cigarettes_per_day"],
                is_smoker=data["is_smoker"],
                text=data["text"],
                timestamp=data["timestamp"],
                topic=data.get("topic", ""),
                meets_criterion=data.get("meets_criterion", False),
                confidence=data.get("confidence", 0.0)
            )
            
            entries.append({
                "resource": observation,
                "request": {"method": "POST", "url": "Observation"}
            })
        
        return self._create_bundle(entries)
    
    def create_surgery_procedure_bundle(self, patient_id: str, surgery_data: List[Dict]) -> Dict[str, Any]:
        """
        创建手术Procedure Bundle
        
        Args:
            patient_id: 患者ID
            surgery_data: 手术数据列表，每个元素包含：
                - surgery_name: 手术名称
                - text: 原始文本
                - timestamp: 时间戳
                - topic: 主题
                - meets_criterion: 是否符合条件
                - confidence: 置信度
                
        Returns:
            FHIR Bundle字典
        """
        entries = []
        
        for data in surgery_data:
            procedure = self._create_surgery_procedure(
                patient_id=patient_id,
                surgery_name=data["surgery_name"],
                text=data["text"],
                timestamp=data["timestamp"],
                topic=data.get("topic", ""),
                meets_criterion=data.get("meets_criterion", False),
                confidence=data.get("confidence", 0.0)
            )
            
            entries.append({
                "resource": procedure,
                "request": {"method": "POST", "url": "Procedure"}
            })
        
        return self._create_bundle(entries)
    
    def _create_age_observation(self, patient_id: str, age: int, text: str, timestamp: str,
                               topic: str, meets_criterion: bool, confidence: float) -> Dict[str, Any]:
        """创建年龄Observation资源"""
        resource_id = str(uuid.uuid4())
        
        return {
            "resourceType": "Observation",
            "id": resource_id,
            "meta": {
                "profile": ["http://hl7.org/fhir/StructureDefinition/vitalsigns"]
            },
            "text": {
                "status": "generated",
                "div": f"<div>年龄筛选分析: {age}岁, 符合条件: {'是' if meets_criterion else '否'}, 来源: {topic}</div>"
            },
            "status": "final",
            "category": [{
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                    "code": "vital-signs",
                    "display": "生命体征"
                }]
            }],
            "code": {
                "coding": [{
                    "system": "http://loinc.org",
                    "code": "30525-0",
                    "display": "年龄"
                }]
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "effectiveDateTime": timestamp,
            "valueQuantity": {
                "value": age,
                "unit": "岁",
                "system": "http://unitsofmeasure.org",
                "code": "a"
            },
            "interpretation": [{
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                    "code": "POS" if meets_criterion else "NEG",
                    "display": "阳性" if meets_criterion else "阴性"
                }]
            }],
            "note": [{
                "text": f"置信度: {confidence:.2f}, 原始文本: {text[:100]}..."
            }]
        }
    
    def _create_smoking_observation(self, patient_id: str, cigarettes_per_day: int, 
                                   is_smoker: bool, text: str, timestamp: str,
                                   topic: str, meets_criterion: bool, confidence: float) -> Dict[str, Any]:
        """创建吸烟Observation资源"""
        resource_id = str(uuid.uuid4())
        
        return {
            "resourceType": "Observation",
            "id": resource_id,
            "meta": {
                "profile": ["http://hl7.org/fhir/StructureDefinition/smokingstatus"]
            },
            "text": {
                "status": "generated",
                "div": f"<div>吸烟状态分析: {'吸烟者' if is_smoker else '不吸烟者'}, 每日{cigarettes_per_day}支/天, 符合条件: {'是' if meets_criterion else '否'}, 来源: {topic}</div>"
            },
            "status": "final",
            "category": [{
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                    "code": "social-history",
                    "display": "社会史"
                }]
            }],
            "code": {
                "coding": [{
                    "system": "http://loinc.org",
                    "code": "72166-2",
                    "display": "烟草吸烟状态"
                }]
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "effectiveDateTime": timestamp,
            "valueCodeableConcept": {
                "coding": [{
                    "system": "http://snomed.info/sct",
                    "code": "77176002" if is_smoker else "8392000",
                    "display": "吸烟者" if is_smoker else "不吸烟者"
                }]
            },
            "component": [{
                "code": {
                    "coding": [{
                        "system": "http://loinc.org",
                        "code": "74013-4",
                        "display": "每日吸烟量"
                    }]
                },
                "valueQuantity": {
                    "value": cigarettes_per_day,
                    "unit": "支/天",
                    "system": "http://unitsofmeasure.org",
                    "code": "{cigarettes}/d"
                }
            }],
            "interpretation": [{
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                    "code": "POS" if meets_criterion else "NEG",
                    "display": "阳性" if meets_criterion else "阴性"
                }]
            }],
            "note": [{
                "text": f"置信度: {confidence:.2f}, 原始文本: {text[:100]}..."
            }]
        }
    
    def _create_surgery_procedure(self, patient_id: str, surgery_name: str, text: str, 
                                 timestamp: str, topic: str, meets_criterion: bool, 
                                 confidence: float) -> Dict[str, Any]:
        """创建手术Procedure资源"""
        resource_id = str(uuid.uuid4())
        
        return {
            "resourceType": "Procedure",
            "id": resource_id,
            "text": {
                "status": "generated",
                "div": f"<div>手术分析: {surgery_name}, 符合条件: {'是' if meets_criterion else '否'}, 来源: {topic}</div>"
            },
            "status": "completed",
            "code": {
                "coding": [{
                    "system": "http://snomed.info/sct",
                    "code": "80146002",  # 手术代码
                    "display": surgery_name
                }]
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "performedDateTime": timestamp,
            "note": [{
                "text": f"置信度: {confidence:.2f}, 原始文本: {text[:100]}..."
            }]
        }
    
    def _create_bundle(self, entries: List[Dict]) -> Dict[str, Any]:
        """创建FHIR Bundle"""
        return {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }
    
    def create_test_bundle(self) -> Dict[str, Any]:
        """创建测试Bundle"""
        test_entries = [
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": "test-observation-1",
                    "status": "final",
                    "code": {
                        "coding": [{
                            "system": "http://loinc.org",
                            "code": "30525-0",
                            "display": "年龄"
                        }]
                    },
                    "valueQuantity": {
                        "value": 65,
                        "unit": "岁"
                    }
                },
                "request": {"method": "POST", "url": "Observation"}
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": "test-observation-2",
                    "status": "final",
                    "code": {
                        "coding": [{
                            "system": "http://loinc.org",
                            "code": "30525-0",
                            "display": "年龄"
                        }]
                    },
                    "valueQuantity": {
                        "value": 68,
                        "unit": "岁"
                    }
                },
                "request": {"method": "POST", "url": "Observation"}
            }
        ]
        
        return self._create_bundle(test_entries)