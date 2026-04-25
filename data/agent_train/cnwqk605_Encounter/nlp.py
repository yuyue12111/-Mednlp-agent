# 2024-06-01 GPT-4 FHIR临床文本解析器
# 目的：从中文临床文本中提取急诊PCI手术信息并构建符合FHIR标准的资源包

import re
import uuid
from datetime import datetime
import json

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        # 定义PCI相关关键词
        self.pci_keywords = ["PCI", "经皮冠状动脉介入", "冠脉介入", "支架植入", "支架置入", "球囊扩张"]
        # 定义急诊相关关键词
        self.emergency_keywords = ["急诊", "紧急", "急性", "急救", "急症"]
        # 定义择期相关关键词
        self.elective_keywords = ["择期", "常规", "计划", "预定"]
        # 定义否定词及其作用范围
        self.negation_terms = ["否认", "无", "未", "没有", "排除", "不伴有", "未行", "未做", "拒绝", "不愿"]
        self.negation_window = 15  # 否定词作用范围（字符数）
        
    def _check_negation(self, text, term_position):
        """
        检查术语是否被否定
        """
        # 获取术语前的文本片段
        start_pos = max(0, term_position - self.negation_window)
        preceding_text = text[start_pos:term_position]
        
        # 检查是否有否定词
        for negation in self.negation_terms:
            if negation in preceding_text:
                return True
                
        return False
        
    def _extract_procedure_info(self, text):
        """
        从文本中提取手术相关信息
        """
        procedure_info = {
            "presence": False,
            "is_pci": False,
            "is_emergency": False,
            "is_elective": False,
            "text": None
        }
        
        # 检查所有PCI关键词
        for keyword in self.pci_keywords:
            positions = [m.start() for m in re.finditer(keyword, text)]
            for pos in positions:
                if not self._check_negation(text, pos):
                    procedure_info["presence"] = True
                    procedure_info["is_pci"] = True
                    procedure_info["text"] = keyword
                    
                    # 获取关键词周围的文本片段
                    start_pos = max(0, pos - 30)
                    end_pos = min(len(text), pos + 30)
                    context = text[start_pos:end_pos]
                    
                    # 检查是否为急诊
                    for emergency_keyword in self.emergency_keywords:
                        if emergency_keyword in context:
                            procedure_info["is_emergency"] = True
                            break
                    
                    # 检查是否为择期
                    for elective_keyword in self.elective_keywords:
                        if elective_keyword in context:
                            procedure_info["is_elective"] = True
                            break
                            
                    return procedure_info
                    
        return procedure_info
        
    def _create_procedure_resource(self, patient_id, timestamp, procedure_info):
        """
        创建Procedure资源
        """
        procedure_id = str(uuid.uuid1())
        
        # 确定手术类别
        if procedure_info["is_emergency"]:
            category_code = "emergency"
            category_display = "急诊"
        elif procedure_info["is_elective"]:
            category_code = "elective"
            category_display = "择期"
        else:
            # 默认为急诊（根据临床查询要求）
            category_code = "emergency"
            category_display = "急诊"
        
        # 构建Procedure资源
        procedure = {
            "resourceType": "Procedure",
            "id": procedure_id,
            "meta": {
                "profile": [
                    "http://localhost:3456/api/terminology/Profile/cnwqk605-procedure-profile"
                ]
            },
            "text": {
                "status": "generated",
                "div": f"<div xmlns='http://www.w3.org/1999/xhtml'>PCI手术记录：{procedure_info['text']}，类别：{category_display}</div>"
            },
            "status": "completed",
            "category": {
                "coding": [
                    {
                        "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk605-procedure-category-code-system",
                        "code": category_code,
                        "display": category_display
                    }
                ],
                "text": category_display
            },
            "code": {
                "coding": [
                    {
                        "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk605-PCI-code-system",
                        "code": "PCI",
                        "display": "经皮冠状动脉介入治疗"
                    }
                ],
                "text": procedure_info["text"]
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "performedDateTime": timestamp
        }
        
        return procedure
        
    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        """
        从临床文本中解析信息并构建FHIR Bundle
        """
        # 初始化Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "entry": []
        }
        
        # 处理每个病例报告
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", "")
            topic = report.get("topic", "")
            
            # 只处理与手术相关的主题
            if topic in ["手术记录", "治疗", "治疗过程", "手术外伤史", "现病史 发病及诊治经过"]:
                # 提取手术信息
                procedure_info = self._extract_procedure_info(text)
                
                # 如果检测到PCI且未被否定，创建Procedure资源
                if procedure_info["presence"] and procedure_info["is_pci"]:
                    procedure = self._create_procedure_resource(patient_id, timestamp, procedure_info)
                    
                    # 添加到Bundle
                    bundle["entry"].append({
                        "resource": procedure,
                        "request": {
                            "method": "POST",
                            "url": "Procedure"
                        }
                    })
        
        # 设置Bundle的总数
        bundle["total"] = len(bundle["entry"])
        
        return bundle

# 使用示例
if __name__ == "__main__":
    # 初始化生成器
    generator = FHIRResourceBundleGenerator("http://localhost:3456")
    
    # 模拟病例报告数据
    case_reports = [
        {
            "timestamp": "2023-05-15T10:30:00Z",
            "topic": "手术记录",
            "text": "患者因急性心肌梗死急诊入院，行急诊PCI手术，前降支植入支架一枚"
        },
        {
            "timestamp": "2023-05-15T11:45:00Z",
            "topic": "治疗过程",
            "text": "术后患者病情稳定，未行再次介入治疗"
        }
    ]
    
    # 生成FHIR Bundle
    bundle = generator.parse_clinical_text_to_fhir_bundle("patient-123", case_reports)
    
    # 输出结果
    print(json.dumps(bundle, ensure_ascii=False, indent=2))