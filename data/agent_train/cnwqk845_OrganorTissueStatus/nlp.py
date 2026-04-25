import re
import uuid
from datetime import datetime
from typing import List, Dict, Any

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        # 定义肝相关关键词
        self.liver_keywords = ["肝功", "肝功能", "肝不全", "肝脏功能", "肝酶", "转氨酶"]
        # 定义肾相关关键词
        self.renal_keywords = ["肾功", "肾功能", "肾不全", "肾脏功能", "肌酐", "尿素氮"]
        # 定义否定词列表
        self.negation_words = ["无", "否认", "未", "没有", "否", "不", "未见", "排除", "正常", "良好"]
        # 定义功能不全表述
        self.insufficiency_terms = ["不全", "异常", "损害", "受损", "减退", "障碍", "不好", "差"]
        # 定义正常表述
        self.normal_terms = ["正常", "良好", "无恙", "无异常", "阴性"]
        
    def _check_negation(self, text: str, keyword: str, window_size: int = 15) -> bool:
        """
        检查文本中关键词前是否有否定词
        
        Args:
            text: 待检查的文本
            keyword: 关键词
            window_size: 否定词检查窗口大小
            
        Returns:
            bool: 是否存在否定词
        """
        # 找到所有关键词出现的位置
        keyword_positions = [m.start() for m in re.finditer(keyword, text)]
        
        for pos in keyword_positions:
            # 提取关键词前的窗口文本
            start_idx = max(0, pos - window_size)
            preceding_text = text[start_idx:pos]
            
            # 检查前面是否有否定词
            if any(neg_word in preceding_text for neg_word in self.negation_words):
                return True
                
        return False
        
    def _extract_function_status(self, text: str, organ_keywords: List[str]) -> Dict[str, Any]:
        """
        从文本中提取器官功能状态信息
        
        Args:
            text: 临床文本
            organ_keywords: 器官关键词列表
            
        Returns:
            Dict: 包含状态和提取文本的信息
        """
        result = {
            "status": None,
            "extracted_text": "",
            "matched_keyword": ""
        }
        
        # 检查文本中是否包含器官关键词
        found_keywords = [kw for kw in organ_keywords if kw in text]
        if not found_keywords:
            return result
            
        # 使用第一个匹配的关键词
        keyword = found_keywords[0]
        result["matched_keyword"] = keyword
        
        # 检查是否有否定词
        has_negation = self._check_negation(text, keyword)
        
        # 检查是否包含功能不全表述
        has_insufficiency = any(term in text for term in self.insufficiency_terms)
        
        # 检查是否包含正常表述
        has_normal = any(term in text for term in self.normal_terms)
        
        # 逻辑判断
        if has_negation and has_insufficiency:
            # 有否定词且有不全表述 -> 正常
            result["status"] = "normal"
        elif not has_negation and has_insufficiency:
            # 无否定词且有不全表述 -> 不全
            result["status"] = "insufficiency"
        elif has_normal:
            # 有正常表述 -> 正常
            result["status"] = "normal"
        else:
            # 无法确定状态
            result["status"] = None
            
        # 提取相关文本片段
        sentences = re.split(r'[。，；！？]', text)
        for sentence in sentences:
            if keyword in sentence:
                result["extracted_text"] = sentence.strip()
                break
                
        return result
        
    def _create_observation_resource(self, patient_id: str, effective_date: str, 
                                   code_system: str, code_value: str, code_display: str,
                                   value_code: str, value_display: str, 
                                   extracted_text: str, profile_url: str) -> Dict[str, Any]:
        """
        创建Observation资源
        
        Args:
            patient_id: 患者ID
            effective_date: 有效日期
            code_system: 代码系统
            code_value: 代码值
            code_display: 代码显示文本
            value_code: 值代码
            value_display: 值显示文本
            extracted_text: 提取的文本
            profile_url: Profile URL
            
        Returns:
            Dict: Observation资源
        """
        resource_id = str(uuid.uuid1())
        
        return {
            "resourceType": "Observation",
            "id": resource_id,
            "meta": {
                "profile": [profile_url]
            },
            "text": {
                "status": "generated",
                "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\">文本摘录：{extracted_text}</div>"
            },
            "status": "final",
            "category": [{
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                    "code": "laboratory",
                    "display": "实验室检查"
                }]
            }],
            "code": {
                "coding": [{
                    "system": code_system,
                    "code": code_value,
                    "display": code_display
                }],
                "text": code_display
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "effectiveDateTime": effective_date,
            "valueCodeableConcept": {
                "coding": [{
                    "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk845-FunctionStatusCS",
                    "code": value_code,
                    "display": value_display
                }],
                "text": value_display
            }
        }
        
    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        """
        从临床文本解析并生成FHIR Bundle
        
        Args:
            patient_id: 患者ID
            case_reports: 病例报告列表
            ai_algorithm_type: AI算法类型
            
        Returns:
            Dict: FHIR Bundle资源
        """
        # 初始化资源列表
        resources = []
        
        # 处理每个病例报告
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", "")
            
            # 提取肝功能状态
            liver_status = self._extract_function_status(text, self.liver_keywords)
            if liver_status["status"]:
                # 创建肝功能Observation
                liver_obs = self._create_observation_resource(
                    patient_id=patient_id,
                    effective_date=timestamp,
                    code_system="http://loinc.org",
                    code_value="LP15091-9",
                    code_display="肝功能",
                    value_code=liver_status["status"],
                    value_display="正常" if liver_status["status"] == "normal" else "不全",
                    extracted_text=liver_status["extracted_text"],
                    profile_url="http://localhost:3456/api/terminology/Profile/cnwqk845-LiverFunctionStatus"
                )
                resources.append(liver_obs)
                
            # 提取肾功能状态
            renal_status = self._extract_function_status(text, self.renal_keywords)
            if renal_status["status"]:
                # 创建肾功能Observation
                renal_obs = self._create_observation_resource(
                    patient_id=patient_id,
                    effective_date=timestamp,
                    code_system="http://loinc.org",
                    code_value="LP15092-7",
                    code_display="肾功能",
                    value_code=renal_status["status"],
                    value_display="正常" if renal_status["status"] == "normal" else "不全",
                    extracted_text=renal_status["extracted_text"],
                    profile_url="http://localhost:3456/api/terminology/Profile/cnwqk845-RenalFunctionStatus"
                )
                resources.append(renal_obs)
        
        # 创建Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(resources),
            "entry": []
        }
        
        # 添加资源到Bundle
        for resource in resources:
            bundle["entry"].append({
                "resource": resource,
                "request": {
                    "method": "POST",
                    "url": resource["resourceType"]
                }
            })
            
        return bundle