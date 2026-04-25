import uuid
import re
from datetime import datetime

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        self.negation_terms = ["无", "未", "否认", "没有", "不伴", "未见", "排除", "阴性", "否"]
        
    def contains_negation(self, text, match_start, window_size=50):
        start_index = max(0, match_start - window_size)
        preceding_text = text[start_index:match_start]
        for term in self.negation_terms:
            if term in preceding_text:
                return True
        return False
        
    def extract_tumor_diameter(self, text):
        patterns = [
            r'肿瘤(?:直径|大小)[：:\s]*([≥>]?)\s*(\d+\.?\d*)\s*(cm|厘米)',
            r'肿瘤(?:直径|大小)\s*([≥>]?)\s*(\d+\.?\d*)\s*(cm|厘米)',
            r'肿瘤(?:直径|大小)[约为]*\s*([≥>]?)\s*(\d+\.?\d*)\s*(cm|厘米)',
            r'([≥>]?)\s*(\d+\.?\d*)\s*(cm|厘米)的肿瘤(?:直径|大小)'
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                comparison_symbol = match.group(1)
                value_str = match.group(2)
                unit = match.group(3)
                
                if self.contains_negation(text, match.start()):
                    continue
                    
                try:
                    value = float(value_str)
                    return value, comparison_symbol, unit
                except ValueError:
                    continue
                    
        return None, None, None
        
    def parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp"):
        bundle_entries = []
        
        for report in case_reports:
            text = report.get('text', '')
            timestamp = report.get('timestamp', '')
            topic = report.get('topic', '')
            
            value, comparison_symbol, unit = self.extract_tumor_diameter(text)
            
            if value is not None:
                observation_id = str(uuid.uuid1())
                
                observation_resource = {
                    "resourceType": "Observation",
                    "id": observation_id,
                    "meta": {
                        "profile": [
                            "http://localhost:3456/api/terminology/Profile/cnwqk705-TumorDiameterProfile"
                        ]
                    },
                    "text": {
                        "status": "generated",
                        "div": f"从文本中提取肿瘤直径信息: {text}"
                    },
                    "status": "final",
                    "code": {
                        "coding": [
                            {
                                "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk705-TumorDiameterCodeCS",
                                "code": "tumor-diameter",
                                "display": "肿瘤直径"
                            }
                        ],
                        "text": "肿瘤直径"
                    },
                    "valueQuantity": {
                        "value": value,
                        "system": "http://unitsofmeasure.org",
                        "code": "cm"
                    },
                    "subject": {
                        "reference": f"Patient/{patient_id}"
                    },
                    "effectiveDateTime": timestamp
                }
                
                bundle_entry = {
                    "resource": observation_resource,
                    "request": {
                        "method": "POST",
                        "url": "Observation"
                    }
                }
                
                bundle_entries.append(bundle_entry)
        
        fhir_bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(bundle_entries),
            "entry": bundle_entries
        }
        
        return fhir_bundle