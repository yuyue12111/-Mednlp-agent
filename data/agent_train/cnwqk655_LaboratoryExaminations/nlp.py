import uuid
import re
import json
from datetime import datetime

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        self.negation_words = ["无", "未", "否认", "不", "没有", "从未", "否", "未曾", "未行", "未进行", "拒绝", "否认有"]
        self.procedure_profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk655-RightHeartCatheterizationProfile"
        self.procedure_code_system = "http://localhost:3456/api/terminology/CodeSystem/cnwqk655-RightHeartCatheterizationCodeSystem"
        self.procedure_code = "right_heart_catheterization"
        self.procedure_display = "右心导管检查"

    def _contains_negation(self, text, keyword):
        """
        检查文本中是否包含关键词且没有被否定
        """
        if keyword not in text:
            return False
        
        # 查找关键词的位置
        keyword_positions = [m.start() for m in re.finditer(keyword, text)]
        
        for pos in keyword_positions:
            # 获取关键词前的文本（最多前50个字符）
            preceding_text = text[max(0, pos-50):pos]
            
            # 检查前文是否有否定词
            for negation_word in self.negation_words:
                if negation_word in preceding_text:
                    return True
        
        return False

    def _infer_procedure_status(self, text):
        """
        从文本中推断Procedure的状态
        """
        text_lower = text.lower()
        
        if any(word in text_lower for word in ["计划", "将行", "准备", "拟行", "建议"]):
            return "planned"
        elif any(word in text_lower for word in ["进行中", "正在", "术中", "操作中"]):
            return "in-progress"
        elif any(word in text_lower for word in ["完成", "已行", "做过", "曾行", "施行", "执行", "进行了"]):
            return "completed"
        else:
            # 默认视为已完成
            return "completed"

    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        """
        从临床文本中解析右心导管检查信息并生成FHIR Bundle
        """
        # 初始化Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": 0,
            "entry": []
        }
        
        # 遍历所有病例报告
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", "")
            
            # 检查是否包含右心导管检查且没有被否定
            if "右心导管检查" in text and not self._contains_negation(text, "右心导管检查"):
                # 创建Procedure资源
                procedure_id = str(uuid.uuid1())
                
                # 推断状态
                status = self._infer_procedure_status(text)
                
                # 构建Procedure资源
                procedure_resource = {
                    "resourceType": "Procedure",
                    "id": procedure_id,
                    "meta": {
                        "profile": [self.procedure_profile_url]
                    },
                    "text": {
                        "status": "generated",
                        "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\">文本摘录：{text}</div>"
                    },
                    "status": status,
                    "code": {
                        "coding": [{
                            "system": self.procedure_code_system,
                            "code": self.procedure_code,
                            "display": self.procedure_display
                        }],
                        "text": "右心导管检查"
                    },
                    "subject": {
                        "reference": f"Patient/{patient_id}"
                    }
                }
                
                # 如果状态是completed或in-progress且有时间戳，设置performedDateTime
                if status in ["completed", "in-progress"] and timestamp:
                    try:
                        # 尝试解析时间戳
                        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                        procedure_resource["performedDateTime"] = dt.isoformat()
                    except (ValueError, TypeError):
                        # 时间戳格式无效，跳过
                        pass
                
                # 创建Bundle entry
                entry = {
                    "resource": procedure_resource,
                    "request": {
                        "method": "POST",
                        "url": "Procedure"
                    }
                }
                
                bundle["entry"].append(entry)
        
        bundle["total"] = len(bundle["entry"])
        return bundle