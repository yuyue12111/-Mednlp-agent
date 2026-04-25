# 2025-08-23 GPT-4o 本版本创建目的：从中文医疗文档中提取研究知情同意信息并生成符合FHIR标准的Consent资源Bundle
import uuid
import re
from datetime import datetime

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base

    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        """
        解析临床文本生成FHIR Bundle资源包
        
        Args:
            patient_id: 患者资源ID
            case_reports: 临床报告列表，每个报告包含timestamp、topic和text字段
            ai_algorithm_type: 算法类型，默认为nlp
            
        Returns:
            FHIR Bundle资源包，包含生成的Consent资源
        """
        # 初始化Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": 0,
            "entry": []
        }

        # 处理每个临床报告
        for report in case_reports:
            if report.get("topic") == "临床研究 知情同意":
                # 提取和处理知情同意信息
                consent_resource = self._process_consent_report(patient_id, report)
                if consent_resource:
                    bundle["entry"].append({
                        "resource": consent_resource,
                        "request": {
                            "method": "POST",
                            "url": "Consent"
                        }
                    })

        bundle["total"] = len(bundle["entry"])
        return bundle

    def _process_consent_report(self, patient_id, report):
        """
        处理单个知情同意报告并生成Consent资源
        
        Args:
            patient_id: 患者资源ID
            report: 单个临床报告字典
            
        Returns:
            符合FHIR标准的Consent资源或None
        """
        text = report.get("text", "")
        timestamp = report.get("timestamp", "")
        
        # 提取同意日期
        consent_date = self._extract_consent_date(text) or timestamp
        
        # 提取同意类别
        categories = self._extract_consent_categories(text)
        
        # 构建Consent资源
        consent_resource = self._build_consent_resource(
            patient_id, text, consent_date, categories
        )
        
        return consent_resource

    def _extract_consent_date(self, text):
        """
        从文本中提取同意日期
        
        Args:
            text: 临床文本内容
            
        Returns:
            ISO格式的日期字符串或None
        """
        # 多种日期格式匹配模式
        patterns = [
            r'于(\d{4})年(\d{1,2})月(\d{1,2})日',
            r'于(\d{4})-(\d{1,2})-(\d{1,2})',
            r'于(\d{4})/(\d{1,2})/(\d{1,2})',
            r'日期[:：]?\s*(\d{4})年(\d{1,2})月(\d{1,2})日'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    year = int(match.group(1))
                    month = int(match.group(2))
                    day = int(match.group(3))
                    return f"{year:04d}-{month:02d}-{day:02d}T00:00:00Z"
                except (ValueError, IndexError):
                    continue
        
        return None

    def _extract_consent_categories(self, text):
        """
        从文本中提取同意类别信息
        
        Args:
            text: 临床文本内容
            
        Returns:
            同意类别列表
        """
        categories = []
        
        # 必须包含的研究知情同意类别
        base_category = {
            "coding": [{
                "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk395-research-consent-category",
                "code": "study-consent",
                "display": "研究知情同意"
            }]
        }
        categories.append(base_category)
        
        # 检查其他同意类型
        consent_types = {
            "bio-specimen": ["生物标本", "标本使用", "样本使用", "活检", "血液样本", "组织样本"],
            "future-use": ["未来研究", "后续研究", "进一步研究", "长期使用", "后续使用"]
        }
        
        for code, keywords in consent_types.items():
            if any(keyword in text for keyword in keywords):
                categories.append({
                    "coding": [{
                        "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk395-research-consent-category",
                        "code": code,
                        "display": "生物标本使用同意" if code == "bio-specimen" else "未来研究使用同意"
                    }]
                })
        
        return categories

    def _build_consent_resource(self, patient_id, text, consent_date, categories):
        """
        构建符合FHIR标准的Consent资源
        
        Args:
            patient_id: 患者资源ID
            text: 原始文本内容
            consent_date: 同意日期
            categories: 同意类别列表
            
        Returns:
            Consent资源字典
        """
        # 生成资源ID
        resource_id = str(uuid.uuid1())
        
        # 构建Consent资源
        consent_resource = {
            "resourceType": "Consent",
            "id": resource_id,
            "text": {
                "status": "generated",
                "div": f"<div xmlns='http://www.w3.org/1999/xhtml'>文本摘录：{text[:100]}...</div>"
            },
            "meta": {
                "profile": ["http://localhost:3456/api/terminology/Profile/cnwqk395-research-informed-consent"]
            },
            "status": "active",
            "scope": {
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/consentscope",
                    "code": "research",
                    "display": "Research"
                }]
            },
            "category": categories,
            "patient": {
                "reference": f"Patient/{patient_id}"
            },
            "policy": [{
                "authority": "http://localhost:3456/api/consent-policy",
                "uri": "http://localhost:3456/api/consent-policy"
            }],
            "sourceAttachment": {
                "contentType": "application/pdf",
                "title": "知情同意书",
                "url": f"{self.fhir_api_base}/consent-forms/{resource_id}.pdf"
            }
        }
        
        # 添加日期时间（如果可用）
        if consent_date:
            # 确保日期格式正确
            try:
                # 尝试解析和标准化日期格式
                if "T" not in consent_date:
                    consent_date = consent_date.replace(" ", "T")
                if not consent_date.endswith("Z"):
                    consent_date += "Z"
                consent_resource["dateTime"] = consent_date
            except (ValueError, TypeError):
                # 日期格式无效时跳过
                pass
        
        return consent_resource