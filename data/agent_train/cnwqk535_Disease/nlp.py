import uuid
import re
from datetime import datetime

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        # 否定词列表，用于检测否定描述
        self.negation_words = ["无", "没有", "未", "否", "不", "从未", "没", "否认", "排除", "未见"]
        # 精神疾病术语到ICD-10代码的映射
        self.mental_illness_mapping = {
            "抑郁症": "F32",
            "焦虑症": "F41",
            "精神分裂症": "F20",
            "双相情感障碍": "F31",
            "强迫症": "F42",
            "创伤后应激障碍": "F43",
            "自闭症": "F84",
            "多动症": "F90",
            "痴呆": "F03",
            "阿尔茨海默病": "F00",
            "精神疾病": "F99",
            "躁狂症": "F30",
            "恐惧症": "F40",
            "惊恐障碍": "F41.0",
            "广泛性焦虑": "F41.1",
            "应激障碍": "F43",
            "适应障碍": "F43.2",
            "分离障碍": "F44",
            "躯体形式障碍": "F45",
            "神经性厌食": "F50.0",
            "神经性贪食": "F50.2",
            "失眠症": "F51.0",
            "睡行症": "F51.3",
            "性功能障碍": "F52",
            "人格障碍": "F60",
            "偏执型人格": "F60.0",
            "分裂样人格": "F60.1",
            "反社会人格": "F60.2",
            "边缘型人格": "F60.3",
            "依赖型人格": "F60.7",
            "精神发育迟滞": "F70",
            "儿童孤独症": "F84.0",
            "阿斯伯格": "F84.5",
            "抽动障碍": "F95",
            "酒精依赖": "F10.2",
            "药物依赖": "F11-F19",
            "器质性精神障碍": "F09"
        }

    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        """
        从临床文本中解析精神疾病信息并生成FHIR Bundle
        
        Args:
            patient_id: 患者ID
            case_reports: 病例报告列表
            ai_algorithm_type: 算法类型，默认为"nlp"
            
        Returns:
            FHIR Bundle资源
        """
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "entry": []
        }

        # 处理所有病例报告
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", "")
            topic = report.get("topic", "")
            
            # 提取可能的精神疾病信息
            conditions = self.extract_mental_illness_conditions(text)
            
            # 为每个提取的条件创建FHIR资源
            for condition_info in conditions:
                condition_resource = self.create_condition_resource(
                    patient_id, condition_info, text, timestamp
                )
                
                if condition_resource:
                    entry = {
                        "resource": condition_resource,
                        "request": {
                            "method": "POST",
                            "url": "Condition"
                        }
                    }
                    bundle["entry"].append(entry)

        bundle["total"] = len(bundle["entry"])
        return bundle

    def extract_mental_illness_conditions(self, text):
        """
        从文本中提取精神疾病信息
        
        Args:
            text: 临床文本
            
        Returns:
            提取的精神疾病信息列表
        """
        conditions = []
        
        # 检查文本中是否包含精神疾病术语
        for term, code in self.mental_illness_mapping.items():
            if term in text:
                # 检查是否有否定描述
                if not self.has_negation(text, term):
                    conditions.append({
                        "term": term,
                        "code": code,
                        "text": text
                    })
        
        return conditions

    def has_negation(self, text, term):
        """
        检查文本中是否有否定描述
        
        Args:
            text: 临床文本
            term: 医学术语
            
        Returns:
            Boolean: 是否存在否定描述
        """
        # 查找术语在文本中的位置
        term_positions = [m.start() for m in re.finditer(term, text)]
        
        if not term_positions:
            return False
        
        # 检查每个术语出现位置周围是否有否定词
        for pos in term_positions:
            # 获取术语前后的文本窗口（前30个字符，后20个字符）
            start = max(0, pos - 30)
            end = min(len(text), pos + len(term) + 20)
            context = text[start:end]
            
            # 检查否定词
            for negation_word in self.negation_words:
                if negation_word in context:
                    # 进一步确认否定词是否针对当前术语
                    negation_pos = context.find(negation_word)
                    term_pos_in_context = pos - start
                    
                    # 如果否定词在术语之前，且距离较近，则认为是否定描述
                    if negation_pos < term_pos_in_context and (term_pos_in_context - negation_pos) < 15:
                        return True
        
        return False

    def create_condition_resource(self, patient_id, condition_info, original_text, timestamp):
        """
        创建Condition资源
        
        Args:
            patient_id: 患者ID
            condition_info: 疾病信息
            original_text: 原始文本
            timestamp: 时间戳
            
        Returns:
            Condition资源字典
        """
        condition_id = str(uuid.uuid1())
        term = condition_info["term"]
        code = condition_info["code"]
        
        # 构建Condition资源
        condition = {
            "resourceType": "Condition",
            "id": condition_id,
            "meta": {
                "profile": [
                    "http://localhost:3456/api/terminology/Profile/cnwqk535-mental-illness-condition-profile"
                ]
            },
            "text": {
                "status": "generated",
                "div": f"<div xmlns='http://www.w3.org/1999/xhtml'>从文本中提取精神疾病信息: {original_text}</div>"
            },
            "clinicalStatus": {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                        "code": "active",
                        "display": "现患"
                    }
                ],
                "text": "现患"
            },
            "verificationStatus": {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                        "code": "confirmed",
                        "display": "已确认"
                    }
                ],
                "text": "已确认"
            },
            "code": {
                "coding": [
                    {
                        "system": "http://localhost:3456/api/terminology/CodeSystem/icd10",
                        "code": code,
                        "display": term
                    }
                ],
                "text": term
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "recordedDate": datetime.now().isoformat() if not timestamp else timestamp
        }

        return condition