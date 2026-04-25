import re
import uuid
import json
from datetime import datetime

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        # 定义BMI代码系统URL
        self.bmi_code_system_url = "http://localhost:3456/api/terminology/CodeSystem/cnwqk275-bmi-codesystem"
        self.bmi_qualitative_code_system_url = "http://localhost:3456/api/terminology/CodeSystem/cnwqk275-bmi-qualitative-codesystem"
        self.bmi_profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk275-bmi-observation-profile"
        # 否定词列表，用于排除否定描述
        self.negation_terms = ["无", "否", "否认", "未", "不", "没有", "未见", "未发现", "排除", "拒绝", "拒绝承认"]

    def extract_height_weight(self, text):
        """
        从文本中提取身高和体重信息
        返回: (height_value, height_unit, weight_value, weight_unit) 或 None
        """
        # 常见身高体重表达模式
        patterns = [
            # 格式: 身高xxx cm/米，体重xxx kg/公斤
            r"身高[：:]*\s*(\d+\.?\d*)\s*(cm|厘米|米|m)[，,]*\s*体重[：:]*\s*(\d+\.?\d*)\s*(kg|公斤|千克)",
            # 格式: 体重xxx kg/公斤，身高xxx cm/米
            r"体重[：:]*\s*(\d+\.?\d*)\s*(kg|公斤|千克)[，,]*\s*身高[：:]*\s*(\d+\.?\d*)\s*(cm|厘米|米|m)",
            # 格式: 身高xxx，体重xxx (缺省单位)
            r"身高[：:]*\s*(\d+\.?\d*)\s*[，,]*\s*体重[：:]*\s*(\d+\.?\d*)",
            # 格式: 体重xxx，身高xxx (缺省单位)
            r"体重[：:]*\s*(\d+\.?\d*)\s*[，,]*\s*身高[：:]*\s*(\d+\.?\d*)",
            # 格式: 身高xxxcm体重xxxkg (无分隔)
            r"身高[：:]*\s*(\d+\.?\d*)(cm|厘米|米|m)\s*体重[：:]*\s*(\d+\.?\d*)(kg|公斤|千克)",
            # 格式: 体重xxxkg身高xxxcm (无分隔)
            r"体重[：:]*\s*(\d+\.?\d*)(kg|公斤|千克)\s*身高[：:]*\s*(\d+\.?\d*)(cm|厘米|米|m)",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = match.groups()
                if len(groups) >= 4:
                    # 有单位的情况
                    if "身高" in pattern and "体重" in pattern:
                        height_val = float(groups[0])
                        height_unit = groups[1]
                        weight_val = float(groups[2])
                        weight_unit = groups[3]
                    else:
                        height_val = float(groups[2])
                        height_unit = groups[3]
                        weight_val = float(groups[0])
                        weight_unit = groups[1]
                elif len(groups) == 2:
                    # 无单位的情况，假设身高单位为cm，体重单位为kg
                    if "身高" in pattern and "体重" in pattern:
                        height_val = float(groups[0])
                        height_unit = "cm"
                        weight_val = float(groups[1])
                        weight_unit = "kg"
                    else:
                        height_val = float(groups[1])
                        height_unit = "cm"
                        weight_val = float(groups[0])
                        weight_unit = "kg"
                
                # 单位标准化
                if height_unit in ["米", "m"]:
                    height_val = height_val * 100  # 转换为cm
                    height_unit = "cm"
                elif height_unit in ["厘米", "cm"]:
                    height_unit = "cm"
                
                if weight_unit in ["公斤", "千克"]:
                    weight_unit = "kg"
                
                return height_val, height_unit, weight_val, weight_unit
        
        return None

    def calculate_bmi(self, height_cm, weight_kg):
        """计算BMI值"""
        if height_cm <= 0 or weight_kg <= 0:
            return None
        height_m = height_cm / 100
        return weight_kg / (height_m ** 2)

    def check_negation(self, text, window_size=10):
        """
        检查文本中是否有否定描述
        window_size: 否定词前后的字符数，用于确定否定范围
        """
        for negation_term in self.negation_terms:
            if negation_term in text:
                # 简单检查：如果否定词附近有"身高"或"体重"，则认为是否定
                negation_index = text.find(negation_term)
                start = max(0, negation_index - window_size)
                end = min(len(text), negation_index + len(negation_term) + window_size)
                context = text[start:end]
                
                if "身高" in context or "体重" in context or "BMI" in context:
                    return True
        return False

    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        # 初始化Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": 0,
            "entry": []
        }
        
        # 遍历所有case_reports，寻找包含身高体重信息的文本
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", "")
            
            # 检查是否有否定描述
            if self.check_negation(text):
                continue  # 跳过否定描述的文本
            
            # 提取身高体重信息
            result = self.extract_height_weight(text)
            if result is None:
                continue
                
            height_val, height_unit, weight_val, weight_unit = result
            
            # 计算BMI
            if height_unit != "cm":
                # 确保身高单位为cm
                continue
                
            bmi_value = self.calculate_bmi(height_val, weight_val)
            if bmi_value is None:
                continue
                
            # 确定定性评估值
            if 18 <= bmi_value <= 36:
                qualitative_code = "within-range"
                qualitative_display = "范围内"
            else:
                qualitative_code = "out-of-range"
                qualitative_display = "范围外"
            
            # 生成Observation资源
            observation_id = str(uuid.uuid1())
            
            # 构建文本摘录
            text_excerpt = f"从文本'{text}'中提取出身高{height_val}{height_unit}，体重{weight_val}{weight_unit}，计算得出BMI值{bmi_value:.2f}kg/m²。"
            
            observation = {
                "resourceType": "Observation",
                "id": observation_id,
                "text": {
                    "status": "generated",
                    "div": f"<div xmlns='http://www.w3.org/1999/xhtml'>{text_excerpt}</div>"
                },
                "meta": {
                    "profile": [self.bmi_profile_url]
                },
                "status": "final",
                "category": [{
                    "coding": [{
                        "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                        "code": "vital-signs",
                        "display": "生命体征"
                    }],
                    "text": "生命体征"
                }],
                "code": {
                    "coding": [{
                        "system": self.bmi_code_system_url,
                        "code": "BMI",
                        "display": "身体质量指数"
                    }],
                    "text": "身体质量指数"
                },
                "subject": {
                    "reference": f"Patient/{patient_id}"
                },
                "effectiveDateTime": timestamp,
                "valueQuantity": {
                    "value": round(bmi_value, 2),
                    "unit": "kg/m²",
                    "system": "http://unitsofmeasure.org",
                    "code": "kg/m2"
                },
                "extension": [{
                    "url": "http://localhost:3456/api/terminology/Extension/cnwqk275-bmi-qualitative-extension",
                    "valueCodeableConcept": {
                        "coding": [{
                            "system": self.bmi_qualitative_code_system_url,
                            "code": qualitative_code,
                            "display": qualitative_display
                        }],
                        "text": qualitative_display
                    }
                }]
            }
            
            # 添加到Bundle
            bundle_entry = {
                "resource": observation,
                "request": {
                    "method": "POST",
                    "url": "Observation"
                }
            }
            
            bundle["entry"].append(bundle_entry)
        
        bundle["total"] = len(bundle["entry"])
        return bundle