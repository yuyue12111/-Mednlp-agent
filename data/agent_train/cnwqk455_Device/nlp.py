# 2024-06-07 DeepSeek-V3 本版本创建目的：从临床文本中提取术前胸部对比增强CT信息并生成FHIR Procedure资源
import uuid
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base

    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        # 初始化FHIR Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": 0,
            "entry": []
        }

        # 首先提取所有手术记录
        surgical_records = []
        for report in case_reports:
            if report.get('topic') == '手术记录' and report.get('timestamp'):
                surgical_records.append(report)
        
        # 如果没有手术记录，直接返回空bundle
        if not surgical_records:
            return bundle
        
        # 对每个手术记录，查找术前1-2周内的辅助检查
        for surgery in surgical_records:
            try:
                surgery_time = datetime.fromisoformat(surgery['timestamp'].replace('Z', ''))
                # 计算术前1-2周的时间范围
                start_time = surgery_time - timedelta(days=14)
                end_time = surgery_time # - timedelta(days=7)
                
                # 查找时间范围内的辅助检查
                for report in case_reports:
                    if (report.get('topic', '').startswith('辅助检查') and 
                        report.get('timestamp') and
                        report.get('text')):
                        
                        try:
                            report_time = datetime.fromisoformat(report['timestamp'].replace('Z', ''))
                            if start_time <= report_time <= end_time:
                                print(report['text'])
                                # 检查是否为胸部对比增强CT
                                if self._is_chest_contrast_ct(report['text']):
                                    # 生成Procedure资源
                                    procedure_resource = self._create_procedure_resource(
                                        patient_id, report['text'], report['timestamp']
                                    )
                                    
                                    # 创建Bundle Entry
                                    entry = {
                                        "resource": procedure_resource,
                                        "request": {
                                            "method": "POST",
                                            "url": "Procedure"
                                        }
                                    }
                                    bundle['entry'].append(entry)
                        except (ValueError, TypeError):
                            continue
            except (ValueError, TypeError):
                continue
        
        bundle['total'] = len(bundle['entry'])
        return bundle

    def _is_chest_contrast_ct(self, text: str) -> bool:
        """判断文本是否描述胸部对比增强CT检查"""
        # 定义匹配规则
        chest_patterns = [r'胸部', r'胸', r'肺']
        ct_patterns = [r'CT', r'计算机断层扫描']
        contrast_patterns = [r'增强', r'对比', r'造影']
        
        # 检查是否包含所有必要元素
        has_chest = any(re.search(pattern, text) for pattern in chest_patterns)
        has_ct = any(re.search(pattern, text) for pattern in ct_patterns)
        has_contrast = any(re.search(pattern, text) for pattern in contrast_patterns)
        
        return has_chest and has_ct and has_contrast

    def _create_procedure_resource(self, patient_id: str, text: str, timestamp: str) -> Dict[str, Any]:
        """创建符合Profile的Procedure资源"""
        procedure_id = str(uuid.uuid1())
        
        return {
            "resourceType": "Procedure",
            "id": procedure_id,
            "meta": {
                "profile": ["http://localhost:3456/api/terminology/Profile/cnwqk455-preoperative-chest-ct-with-contrast-profile"]
            },
            "text": {
                "status": "generated",
                "div": f"文本摘录：{text}"
            },
            "code": {
                "coding": [{
                    "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk455-ct-procedure-codes",
                    "code": "chest-ct-with-contrast",
                    "display": "胸部对比增强CT"
                }]
            },
            "bodySite": [{
                "coding": [{
                    "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk455-body-sites",
                    "code": "chest",
                    "display": "胸部"
                }],
                "text": self._extract_body_site_detail(text)
            }],
            "extension": [
                {
                    "url": "http://localhost:3456/api/terminology/StructureDefinition/cnwqk455-contrast-used",
                    "valueBoolean": True
                },
                {
                    "url": "http://localhost:3456/api/terminology/StructureDefinition/cnwqk455-preoperative-indicator",
                    "valueBoolean": True
                }
            ],
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "status": "completed",
            "performedDateTime": timestamp
        }

    def _extract_body_site_detail(self, text: str) -> str:
        """从文本中提取具体的身体部位信息"""
        # 尝试提取更具体的部位信息
        patterns = [
            r'右肺上叶', r'右肺下叶', r'左肺上叶', r'左肺下叶',
            r'右上肺', r'右下肺', r'左上肺', r'左下肺',
            r'右肺', r'左肺'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        
        return ""  # 如果没有提取到具体部位，返回空字符串
