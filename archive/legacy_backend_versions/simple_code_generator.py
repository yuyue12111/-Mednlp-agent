#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化版医学NLP代码生成器
专注于核心功能：根据临床描述生成可执行的NLP代码
"""

import re
import json
from typing import List, Dict, Any
from datetime import datetime

class SimpleCodeGenerator:
    """简化版代码生成器"""
    
    def __init__(self):
        """初始化代码生成器"""
        self.templates = self._load_templates()
    
    def _load_templates(self) -> Dict[str, str]:
        """加载代码模板"""
        return {
            "age": self._get_age_template(),
            "smoking": self._get_smoking_template(),
            "surgery": self._get_surgery_template()
        }
    
    def generate_code(self, clinical_query: str, problem_type: str = "age", 
                     emr_data: List[Dict] = None) -> Dict[str, Any]:
        """
        生成NLP代码
        
        Args:
            clinical_query: 临床查询条件
            problem_type: 问题类型 (age, smoking, surgery)
            emr_data: 模拟EMR数据
            
        Returns:
            生成的代码和元数据
        """
        # 确定使用哪个模板
        template_type = problem_type if problem_type in self.templates else "age"
        
        # 解析临床查询条件
        parsed_query = self._parse_query(clinical_query, problem_type)
        
        # 获取测试数据
        test_data = emr_data or self._get_test_data(problem_type)
        
        # 生成代码
        template = self.templates[template_type]
        code = self._fill_template(template, clinical_query, parsed_query, test_data)
        
        # 生成元数据
        metadata = {
            "clinical_query": clinical_query,
            "problem_type": problem_type,
            "generated_at": datetime.now().isoformat(),
            "code_length": len(code)
        }
        
        return {
            "code": code,
            "metadata": metadata
        }
    
    def _parse_query(self, query: str, problem_type: str) -> Dict[str, Any]:
        """解析临床查询条件"""
        parsed = {
            "original_query": query,
            "problem_type": problem_type
        }
        
        if problem_type == "age":
            # 解析年龄查询，如"年龄＜75岁"
            match = re.search(r'年龄\s*[<＜]\s*(\d+)\s*岁', query)
            if match:
                parsed["threshold"] = int(match.group(1))
                parsed["comparison"] = "<"
            else:
                parsed["threshold"] = 75  # 默认值
                parsed["comparison"] = "<"
                
        elif problem_type == "smoking":
            # 解析吸烟查询，如"每日吸烟＞5支"
            match = re.search(r'每日?吸烟\s*[>＞]\s*(\d+)\s*支', query)
            if match:
                parsed["threshold"] = int(match.group(1))
                parsed["comparison"] = ">"
            else:
                parsed["threshold"] = 5  # 默认值
                parsed["comparison"] = ">"
                
        elif problem_type == "surgery":
            # 解析手术查询，如"肛门手术患者"
            if "肛门" in query or "肛" in query:
                parsed["surgery_type"] = "肛门手术"
            else:
                parsed["surgery_type"] = "手术"
        
        return parsed
    
    def _get_test_data(self, problem_type: str) -> List[Dict]:
        """获取测试数据"""
        if problem_type == "age":
            return [
                {"text": "患者男性，65岁，因反复咳嗽、咳痰10年入院。", "timestamp": "2023-10-15T08:30:00Z", "topic": "主诉"},
                {"text": "患者基本信息：年龄68岁，性别男。", "timestamp": "2023-10-15T09:00:00Z", "topic": "基本信息"},
                {"text": "患者80岁，有高血压病史。", "timestamp": "2023-10-15T10:00:00Z", "topic": "既往史"}
            ]
        elif problem_type == "smoking":
            return [
                {"text": "患者吸烟20支/天，已有10年吸烟史。", "timestamp": "2023-10-15T08:30:00Z", "topic": "生活习惯"},
                {"text": "患者自述每日吸烟15支。", "timestamp": "2023-10-15T09:00:00Z", "topic": "个人史"},
                {"text": "患者不吸烟。", "timestamp": "2023-10-15T10:00:00Z", "topic": "吸烟史"}
            ]
        elif problem_type == "surgery":
            return [
                {"text": "患者因痔疮行手术治疗。", "timestamp": "2023-10-15T08:30:00Z", "topic": "手术史"},
                {"text": "患者接受肛门瘘管切除术。", "timestamp": "2023-10-15T09:00:00Z", "topic": "治疗记录"}
            ]
        else:
            return [
                {"text": "患者基本信息。", "timestamp": "2023-10-15T08:30:00Z", "topic": "基本信息"}
            ]
    
    def _fill_template(self, template: str, clinical_query: str, 
                      parsed_query: Dict, test_data: List[Dict]) -> str:
        """填充代码模板"""
        # 准备填充数据
        fill_data = {
            "clinical_query": clinical_query,
            "problem_type": parsed_query["problem_type"],
            "threshold": parsed_query.get("threshold", "None"),
            "comparison": json.dumps(parsed_query.get("comparison", ""), ensure_ascii=False),
            "test_data": json.dumps(test_data, ensure_ascii=False, indent=2)
        }
        
        # 填充模板
        code = template
        for key, value in fill_data.items():
            placeholder = f"{{{{{key}}}}}"
            code = code.replace(placeholder, str(value))
        
        return code
    
    def _get_age_template(self) -> str:
        """获取年龄筛选代码模板"""
        return '''# -*- coding: utf-8 -*-
"""
年龄筛选NLP代码生成器
筛选条件：{clinical_query}
"""

import re
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu3"):
        self.fhir_api_base = fhir_api_base
        self.age_threshold = {threshold}
        self.comparison = {comparison}
    
    def parse_clinical_text_to_fhir_bundle(self, patient_id: str, case_reports: List[Dict[str, str]], 
                                          ai_algorithm_type: str = "nlp") -> Dict[str, Any]:
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            topic = report.get("topic", "")
            
            # 提取年龄
            age = self._extract_age(text)
            if age is not None:
                # 检查是否符合条件
                meets_criterion = self._check_criterion(age)
                
                # 创建Observation资源
                observation = self._create_observation(patient_id, text, timestamp, age, meets_criterion, topic)
                
                if observation:
                    entries.append({
                        "resource": observation,
                        "request": {"method": "POST", "url": "Observation"}
                    })
        
        # 构建Bundle
        return {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }
    
    def _extract_age(self, text: str):
        """从文本中提取年龄"""
        patterns = [
            r'年龄\\s*(\\d+)\\s*岁',
            r'(\\d+)\\s*岁',
            r'年龄[:：]\\s*(\\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    age = int(match.group(1))
                    if 0 <= age <= 150:
                        return age
                except (ValueError, IndexError):
                    continue
        return None
    
    def _check_criterion(self, age: int) -> bool:
        """检查年龄是否符合筛选条件"""
        if self.comparison == "<":
            return age < self.age_threshold
        elif self.comparison == ">":
            return age > self.age_threshold
        elif self.comparison == "<=":
            return age <= self.age_threshold
        elif self.comparison == ">=":
            return age >= self.age_threshold
        else:
            return age == self.age_threshold
    
    def _create_observation(self, patient_id: str, text: str, timestamp: str, 
                           age: int, meets_criterion: bool, topic: str) -> Dict[str, Any]:
        """创建Observation资源"""
        return {
            "resourceType": "Observation",
            "id": str(uuid.uuid4()),
            "text": {
                "status": "generated",
                "div": f"<div>年龄筛选分析: {age}岁, 符合条件: {'是' if meets_criterion else '否'}, 来源: {topic}</div>"
            },
            "status": "final",
            "code": {
                "coding": [{
                    "system": "http://loinc.org",
                    "code": "30525-0",
                    "display": "年龄"
                }]
            },
            "subject": {"reference": f"Patient/{patient_id}"},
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
            }]
        }

# 测试代码
if __name__ == "__main__":
    generator = FHIRResourceBundleGenerator()
    
    test_case_reports = {test_data}
    
    patient_id = "test-patient-123"
    
    bundle = generator.parse_clinical_text_to_fhir_bundle(patient_id, test_case_reports)
    
    print("生成的FHIR Bundle:")
    print(json.dumps(bundle, ensure_ascii=False, indent=2))
    print(f"\\n总计: {bundle['total']} 个资源")
    
    # 统计结果
    ages = []
    for entry in bundle.get("entry", []):
        resource = entry.get("resource", {})
        value_quantity = resource.get("valueQuantity", {})
        if "value" in value_quantity:
            ages.append(value_quantity["value"])
    
    print(f"\\n提取到的年龄: {ages}")
    print(f"符合条件（年龄{generator.comparison}{generator.age_threshold}岁）的患者数: {len([age for age in ages if generator._check_criterion(age)])}")
    print("\\n测试完成！")'''
    
    def _get_smoking_template(self) -> str:
        """获取吸烟状态筛选代码模板"""
        return '''# -*- coding: utf-8 -*-
"""
吸烟状态筛选NLP代码生成器
筛选条件：{clinical_query}
"""

import re
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu3"):
        self.fhir_api_base = fhir_api_base
        self.cigarette_threshold = {threshold}
        self.comparison = {comparison}
    
    def parse_clinical_text_to_fhir_bundle(self, patient_id: str, case_reports: List[Dict[str, str]], 
                                          ai_algorithm_type: str = "nlp") -> Dict[str, Any]:
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            topic = report.get("topic", "")
            
            # 提取吸烟信息
            smoking_info = self._extract_smoking(text)
            if smoking_info:
                cigarettes_per_day, is_smoker = smoking_info
                
                # 检查是否符合条件
                meets_criterion = self._check_criterion(cigarettes_per_day, is_smoker)
                
                # 创建Observation资源
                observation = self._create_observation(patient_id, text, timestamp, 
                                                     cigarettes_per_day, is_smoker, 
                                                     meets_criterion, topic)
                
                if observation:
                    entries.append({
                        "resource": observation,
                        "request": {"method": "POST", "url": "Observation"}
                    })
        
        # 构建Bundle
        return {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }
    
    def _extract_smoking(self, text: str):
        """从文本中提取吸烟信息"""
        # 检查是否不吸烟
        if "不吸烟" in text or "无吸烟" in text:
            return 0, False
        
        # 提取吸烟量
        patterns = [
            r'吸烟\\s*(\\d+)\\s*支/天',
            r'每天吸烟\\s*(\\d+)\\s*支',
            r'吸烟量\\s*(\\d+)\\s*支/天'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    cigarettes = int(match.group(1))
                    if 0 <= cigarettes <= 100:
                        return cigarettes, True
                except (ValueError, IndexError):
                    continue
        
        # 检查是否提到吸烟
        if "吸烟" in text or "抽烟" in text:
            return 1, True  # 吸烟者，但数量未知
        
        return None
    
    def _check_criterion(self, cigarettes_per_day: int, is_smoker: bool) -> bool:
        """检查吸烟量是否符合筛选条件"""
        if not is_smoker:
            return False
        
        if self.comparison == ">":
            return cigarettes_per_day > self.cigarette_threshold
        elif self.comparison == "<":
            return cigarettes_per_day < self.cigarette_threshold
        elif self.comparison == ">=":
            return cigarettes_per_day >= self.cigarette_threshold
        elif self.comparison == "<=":
            return cigarettes_per_day <= self.cigarette_threshold
        else:
            return cigarettes_per_day == self.cigarette_threshold
    
    def _create_observation(self, patient_id: str, text: str, timestamp: str, 
                           cigarettes_per_day: int, is_smoker: bool, 
                           meets_criterion: bool, topic: str) -> Dict[str, Any]:
        """创建Observation资源"""
        return {
            "resourceType": "Observation",
            "id": str(uuid.uuid4()),
            "text": {
                "status": "generated",
                "div": f"<div>吸烟状态分析: {'吸烟者' if is_smoker else '不吸烟者'}, 每日{cigarettes_per_day}支/天, 符合条件: {'是' if meets_criterion else '否'}, 来源: {topic}</div>"
            },
            "status": "final",
            "code": {
                "coding": [{
                    "system": "http://loinc.org",
                    "code": "72166-2",
                    "display": "烟草吸烟状态"
                }]
            },
            "subject": {"reference": f"Patient/{patient_id}"},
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
            }]
        }

# 测试代码
if __name__ == "__main__":
    generator = FHIRResourceBundleGenerator()
    
    test_case_reports = {test_data}
    
    patient_id = "test-patient-123"
    
    bundle = generator.parse_clinical_text_to_fhir_bundle(patient_id, test_case_reports)
    
    print("生成的FHIR Bundle:")
    print(json.dumps(bundle, ensure_ascii=False, indent=2))
    print(f"\\n总计: {bundle['total']} 个资源")
    
    # 统计结果
    smoking_counts = []
    for entry in bundle.get("entry", []):
        resource = entry.get("resource", {})
        components = resource.get("component", [])
        for comp in components:
            code = comp.get("code", {}).