"""
医学NLP代码自动生成Agent - 可直接运行的演示版本
"""

import os
import sys
import json
import re
import uuid
import subprocess
from datetime import datetime
from typing import Dict, List, Any, Optional

class MedicalAgent:
    """医学NLP代码自动生成Agent"""
    
    def __init__(self):
        pass
    
    def parse_clinical_query(self, query: str) -> Dict[str, Any]:
        """解析临床查询"""
        query = query.strip()
        
        # 检测查询类型
        if "年龄" in query or "岁" in query:
            query_type = "age"
            # 提取年龄值
            match = re.search(r'年龄\s*[<＜]\s*(\d+)\s*岁', query)
            if match:
                value = int(match.group(1))
                condition = {"operator": "<", "value": value}
            else:
                condition = {"operator": "<", "value": 75}
        elif "吸烟" in query or "烟" in query:
            query_type = "smoking"
            match = re.search(r'吸烟\s*[>＞]\s*(\d+)\s*支', query)
            if match:
                value = int(match.group(1))
                condition = {"operator": ">", "value": value}
            else:
                condition = {"operator": ">", "value": 5}
        elif "血压" in query:
            query_type = "blood_pressure"
            match = re.search(r'血压\s*[>＞]\s*(\d+)/(\d+)', query)
            if match:
                systolic = int(match.group(1))
                diastolic = int(match.group(2))
                condition = {"systolic": systolic, "diastolic": diastolic}
            else:
                condition = {"systolic": 140, "diastolic": 90}
        else:
            query_type = "unknown"
            condition = {"raw_query": query}
        
        return {
            "type": query_type,
            "condition": condition,
            "original_query": query
        }
    
    def generate_age_code(self, age_value: int = 75) -> str:
        """生成年龄筛选代码"""
        return f'''# -*- coding: utf-8 -*-
"""
年龄筛选NLP代码生成器
筛选条件：年龄＜{age_value}岁
"""

import re
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu3"):
        self.fhir_api_base = fhir_api_base
        
    def parse_clinical_text_to_fhir_bundle(self, patient_id: str, case_reports: List[Dict[str, str]]) -> Dict[str, Any]:
        """从临床文本中解析年龄信息并构建FHIR Bundle"""
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            
            # 提取年龄信息
            age = self._extract_age_from_text(text)
            if age is not None:
                # 检查是否符合筛选条件
                meets_criterion = age < {age_value}
                
                # 创建ResearchSubject资源
                research_subject = self._create_research_subject_resource(
                    patient_id, text, timestamp, age, meets_criterion
                )
                
                if research_subject:
                    entries.append({{
                        "resource": research_subject,
                        "request": {{"method": "POST", "url": "ResearchSubject"}}
                    }})
        
        # 构建Bundle
        bundle = {{
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }}
        
        return bundle
    
    def _extract_age_from_text(self, text: str) -> Optional[int]:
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
    
    def _create_research_subject_resource(self, patient_id: str, text: str, 
                                        timestamp: str, age: int, meets_criterion: bool) -> Dict[str, Any]:
        """创建ResearchSubject资源"""
        resource_id = str(uuid.uuid4())
        
        return {{
            "resourceType": "ResearchSubject",
            "id": resource_id,
            "meta": {{
                "profile": ["http://localhost:3456/api/terminology/Profile/cnwqk925-ResearchSubject"]
            }},
            "text": {{
                "status": "generated",
                "div": f"<div>年龄筛选分析: {{age}}岁, 符合条件: {{'是' if meets_criterion else '否'}}</div>"
            }},
            "extension": [
                {{
                    "url": "http://localhost:3456/api/terminology/Extension/cnwqk925-age-extension",
                    "valueInteger": age
                }},
                {{
                    "url": "http://localhost:3456/api/terminology/Extension/cnwqk925-age-criterion",
                    "valueBoolean": meets_criterion
                }}
            ],
            "status": "candidate",
            "study": {{"reference": "ResearchStudy/age-screening-study"}},
            "individual": {{"reference": f"Patient/{{patient_id}}"}},
            "period": {{"start": timestamp}}
        }}

# 测试代码
if __name__ == "__main__":
    generator = FHIRResourceBundleGenerator()
    
    test_case_reports = [
        {{"text": "患者男性，65岁，因反复咳嗽、咳痰10年入院。", "timestamp": "2023-10-15T08:30:00Z", "topic": "主诉"}},
        {{"text": "患者基本信息：年龄68岁，性别男。", "timestamp": "2023-10-15T09:00:00Z", "topic": "基本信息"}},
        {{"text": "患者80岁，有高血压病史。", "timestamp": "2023-10-15T10:00:00Z", "topic": "既往史"}}
    ]
    
    bundle = generator.parse_clinical_text_to_fhir_bundle("test-patient-123", test_case_reports)
    print("生成的FHIR Bundle:")
    print(json.dumps(bundle, ensure_ascii=False, indent=2))
    print(f"\\n总计: {{bundle['total']}} 个资源")
    
    # 统计结果
    ages = []
    for entry in bundle.get("entry", []):
        resource = entry.get("resource", {{}})
        extensions = resource.get("extension", [])
        for ext in extensions:
            if ext.get("url") == "http://localhost:3456/api/terminology/Extension/cnwqk925-age-extension":
                ages.append(ext.get("valueInteger"))
    
    print(f"\\n提取到的年龄: {{ages}}")
    print(f"符合条件（年龄＜{age_value}岁）的患者数: {{len([age for age in ages if age is not None and age < {age_value}])}}")'''
    
    def generate_smoking_code(self, cigarettes: int = 5) -> str:
        """生成吸烟筛选代码"""
        return f'''# -*- coding: utf-8 -*-
"""
吸烟状态筛选NLP代码生成器
筛选条件：每日吸烟＞{cigarettes}支
"""

import re
import json
import uuid
from typing import List, Dict, Any, Optional

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu3"):
        self.fhir_api_base = fhir_api_base
        
    def parse_clinical_text_to_fhir_bundle(self, patient_id: str, case_reports: List[Dict[str, str]]) -> Dict[str, Any]:
        """从临床文本中解析吸烟信息并构建FHIR Bundle"""
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", "")
            
            # 提取吸烟量信息
            cigarettes_per_day = self._extract_cigarettes_from_text(text)
            if cigarettes_per_day is not None:
                # 检查是否符合筛选条件
                meets_criterion = cigarettes_per_day > {cigarettes}
                
                # 创建Observation资源
                observation = self._create_observation_resource(
                    patient_id, text, timestamp, cigarettes_per_day, meets_criterion
                )
                
                if observation:
                    entries.append({{
                        "resource": observation,
                        "request": {{"method": "POST", "url": "Observation"}}
                    }})
        
        # 构建Bundle
        return {{
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }}
    
    def _extract_cigarettes_from_text(self, text: str) -> Optional[int]:
        """从文本中提取每日吸烟量"""
        patterns = [
            r'吸烟\\s*(\\d+)\\s*支',
            r'每天\\s*(\\d+)\\s*支',
            r'每日\\s*(\\d+)\\s*支',
            r'抽烟\\s*(\\d+)\\s*支'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    cigarettes = int(match.group(1))
                    if 0 <= cigarettes <= 100:
                        return cigarettes
                except (ValueError, IndexError):
                    continue
        return None
    
    def _create_observation_resource(self, patient_id: str, text: str, 
                                   timestamp: str, cigarettes: int, meets_criterion: bool) -> Dict[str, Any]:
        """创建Observation资源"""
        return {{
            "resourceType": "Observation",
            "id": str(uuid.uuid4()),
            "status": "final",
            "code": {{
                "coding": [{{
                    "system": "http://loinc.org",
                    "code": "72166-2",
                    "display": "Tobacco smoking status"
                }}]
            }},
            "subject": {{"reference": f"Patient/{{patient_id}}"}},
            "effectiveDateTime": timestamp,
            "valueQuantity": {{
                "value": cigarettes,
                "unit": "支/天",
                "system": "http://unitsofmeasure.org",
                "code": "{{cigarettes}}/d"
            }},
            "interpretation": [{{
                "coding": [{{
                    "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                    "code": "POS" if meets_criterion else "NEG",
                    "display": "阳性" if meets_criterion else "阴性"
                }}]
            }}]
        }}

# 测试代码
if __name__ == "__main__":
    generator = FHIRResourceBundleGenerator()
    
    test_case_reports = [
        {{"text": "患者吸烟20支/天，已有10年吸烟史。", "timestamp": "2023-10-15T08:30:00Z", "topic": "生活习惯"}},
        {{"text": "患者自述每日吸烟15支。", "timestamp": "2023-10-15T09:00:00Z", "topic": "个人史"}},
        {{"text": "患者不吸烟。", "timestamp": "2023-10-15T10:00:00Z", "topic": "吸烟史"}}
    ]
    
    bundle = generator.parse_clinical_text_to_fhir_bundle("test-patient-123", test_case_reports)
    print("生成的FHIR Bundle:")
    print(json.dumps(bundle, ensure_ascii=False, indent=2))
    print(f"\\n总计: {{bundle['total']}} 个资源")
    
    # 统计结果
    smoking_counts = []
    for entry in bundle.get("entry", []):
        resource = entry.get("resource", {{}})
        value_quantity = resource.get("valueQuantity", {{}})
        if "value" in value_quantity:
            smoking_counts.append(value_quantity["value"])
    
    print(f"\\n提取到的吸烟量: {{smoking_counts}}")
    print(f"符合条件（每日吸烟＞{cigarettes}支）的患者数: {{len([count for count in smoking_counts if count > {cigarettes}])}}")'''
    
    def generate_code(self, clinical_query: str) -> str:
        """根据临床查询生成代码"""
        parsed = self.parse_clinical_query(clinical_query)
        
        if parsed["type"] == "age":
            age_value = parsed["condition"].get("value", 75)
            return self.generate_age_code(age_value)
        elif parsed["type"] == "smoking":
            cigarettes = parsed["condition"].get("value", 5)
            return self.generate_smoking_code(cigarettes)
        else:
            return f"# 未知查询类型: {parsed['type']}\n# 原始查询: {clinical_query}"
    
    def create_file(self, clinical_query: str) -> str:
        """创建Python文件"""
        # 生成代码
        code = self.generate_code(clinical_query)
        
        # 创建文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"transformer_nlp_{timestamp}.py"
        file_path = os.path.join(os.getcwd(), "generated_code", file_name)
        
        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        # 写入文件
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(code)
        
        print(f"✓ 代码已生成: {file_path}")
        print(f"✓ 文件大小: {len(code)} 字节")
        
        return file_path
    
    def open_in_vscode(self, file_path: str):
        """在VSCode中打开文件"""
        try:
            if os.path.exists(file_path):
                subprocess.run(["code", file_path], shell=True, check=False)
                print(f"✓ 已在VSCode中打开: {file_path}")
            else:
                print(f"✗ 文件不存在: {file_path}")
        except Exception as e:
            print(f"✗ 打开文件失败: {e}")
    
    def execute_code(self, file_path: str):
        """执行生成的代码"""
        try:
            if os.path.exists(file_path):
                print(f"正在执行: {file_path}")
                result = subprocess.run(
                    [sys.executable, file_path],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                print("\n" + "="*50)
                print("执行结果:")
                print("="*50)
                print(result.stdout)
                
                if result.stderr:
                    print("\n错误信息:")
                    print(result.stderr)
                
                print(f"返回码: {result.returncode}")
            else:
                print(f"✗ 文件不存在: {file_path}")
        except subprocess.TimeoutExpired:
            print("✗ 代码执行超时（30秒）")
        except Exception as e:
            print(f"✗ 执行失败: {e}")

def main():
    """主函数"""
    print("="*60)
    print("医学NLP代码自动生成Agent系统")
    print("="*60)
    print("系统功能:")
    print("1. 解析自然语言临床筛选条件")
    print("2. 自动生成Python NLP解析代码")
    print("3. 在VSCode中打开生成的代码")
    print("4. 执行代码并生成FHIR Bundle")
    print("="*60)
    
    # 创建Agent
    agent = MedicalAgent()
    
    # 示例查询
    examples = [
        "年龄＜75岁",
        "每日吸烟＞5支",
        "血压＞140/90mmHg"
    ]
    
    print("\n示例查询:")
    for i, example in enumerate(examples, 1):
        print(f"{i}. {example}")
    
    print("\n" + "-"*60)
    
    # 获取用户输入
    clinical_query = input("请输入临床筛选条件（或按Enter使用示例）: ").strip()
    
    if not clinical_query:
        clinical_query = examples[0]
        print(f"使用示例: {clinical_query}")
    
    print(f"\n正在处理: {clinical_query}")
    
    # 1. 解析查询
    parsed = agent.parse_clinical_query(clinical_query)
    print(f"✓ 查询类型: {parsed['type']}")
    print(f"✓ 解析条件: {parsed['condition']}")
    
    # 2. 生成代码
    print("\n正在生成Python代码...")
    file_path = agent.create_file(clinical_query)
    
    # 3. 在VSCode中打开
    print("\n正在在VSCode中打开文件...")
    agent.open_in_vscode(file_path)
    
    # 4. 询问是否执行
    print("\n" + "-"*60)
    execute = input("是否要执行生成的代码？(y/n): ").strip().lower()
    
    if execute == 'y':
        print("\n正在执行代码...")
        agent.execute_code(file_path)
    
    print("\n" + "="*60)
    print("演示完成！")
    print(f"生成的代码文件: {file_path}")
    print("="*60)

if __name__ == "__main__":
    main()