// 医学NLP代码自动生成系统 - 前端交互逻辑
document.addEventListener('DOMContentLoaded', function() {
    // 获取DOM元素
    const clinicalQuery = document.getElementById('clinicalQuery');
    const emrData = document.getElementById('emrData');
    const generateBtn = document.getElementById('generateBtn');
    const executeBtn = document.getElementById('executeBtn');
    const codeLoading = document.getElementById('codeLoading');
    const codeOutput = document.getElementById('codeOutput');
    const resultOutput = document.getElementById('resultOutput');
    const generatedCode = document.getElementById('generatedCode');
    const copyCodeBtn = document.getElementById('copyCodeBtn');
    const exampleBtns = document.querySelectorAll('.example-btn');
    const workflowSteps = document.querySelectorAll('.step');
    
    // 示例代码模板 - 基于实际项目中的代码（简化版本）
    const codeTemplates = {
        "年龄＜75岁": `# -*- coding: utf-8 -*-
"""
年龄筛选NLP代码生成器
使用transformers.BertTokenizer配合基于规则的匹配实现
从中文医疗文档中提取年龄相关信息并生成符合FHIR标准的ResearchSubject资源
筛选条件：年龄＜75岁
"""
import re
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from transformers import BertTokenizer
import numpy as np

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        self.tokenizer = BertTokenizer.from_pretrained('bert-base-chinese')
        
        # 年龄相关关键词
        self.age_keywords = ["年龄", "岁", "周岁", "年纪", "年岁", "年", "出生", "生日"]
        
    def parse_clinical_text_to_fhir_bundle(self, patient_id: str, case_reports: List[Dict[str, str]], 
                                         ai_algorithm_type: str = "nlp") -> Dict[str, Any]:
        """
        从临床文本中解析年龄信息并构建FHIR Bundle
        """
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            
            # 提取年龄信息
            age = self._extract_age_from_text(text)
            if age is not None:
                # 检查是否符合筛选条件
                meets_criterion = age < 75
                
                # 创建ResearchSubject资源
                research_subject = self._create_research_subject_resource(
                    patient_id, text, timestamp, age, meets_criterion
                )
                
                if research_subject:
                    entries.append({
                        "resource": research_subject,
                        "request": {"method": "POST", "url": "ResearchSubject"}
                    })
        
        # 构建Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }
        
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
        resource_id = str(uuid.uuid1())
        
        return {
            "resourceType": "ResearchSubject",
            "id": resource_id,
            "meta": {
                "profile": ["http://localhost:3456/api/terminology/Profile/cnwqk925-ResearchSubject"]
            },
            "text": {
                "status": "generated",
                "div": f"<div>年龄筛选分析: {age}岁, 符合条件: {'是' if meets_criterion else '否'}</div>"
            },
            "extension": [
                {
                    "url": "http://localhost:3456/api/terminology/Extension/cnwqk925-age-extension",
                    "valueInteger": age
                },
                {
                    "url": "http://localhost:3456/api/terminology/Extension/cnwqk925-age-criterion",
                    "valueBoolean": meets_criterion
                }
            ],
            "status": "candidate",
            "study": {"reference": "ResearchStudy/age-screening-study"},
            "individual": {"reference": f"Patient/{patient_id}"},
            "period": {"start": timestamp}
        }

# 测试代码
if __name__ == "__main__":
    generator = FHIRResourceBundleGenerator("http://localhost:3456/api/fhir/baseDstu3")
    
    test_case_reports = [
        {"text": "患者男性，65岁，因反复咳嗽、咳痰10年入院。", "timestamp": "2023-10-15T08:30:00Z", "topic": "主诉"},
        {"text": "患者基本信息：年龄68岁，性别男。", "timestamp": "2023-10-15T09:00:00Z", "topic": "基本信息"}
    ]
    
    bundle = generator.parse_clinical_text_to_fhir_bundle("test-patient-123", test_case_reports)
    print(f"生成的FHIR Bundle包含 {bundle['total']} 个资源")`,
        
        "每日吸烟>5支": `# -*- coding: utf-8 -*-
"""
吸烟状态筛选NLP代码生成器
从中文医疗文档中提取吸烟相关信息并生成符合FHIR标准的Observation资源
筛选条件：每日吸烟>5支
"""
import re
import uuid
from typing import List, Dict, Any, Optional
from transformers import BertTokenizer

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        self.tokenizer = BertTokenizer.from_pretrained('bert-base-chinese')
        
        # 吸烟相关关键词
        self.smoking_keywords = ["吸烟", "抽烟", "烟", "支/天", "支每天", "香烟", "烟草"]
        
    def parse_clinical_text_to_fhir_bundle(self, patient_id: str, case_reports: List[Dict[str, str]], 
                                         ai_algorithm_type: str = "nlp") -> Dict[str, Any]:
        """
        从临床文本中解析吸烟信息并构建FHIR Bundle
        """
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", "")
            
            # 提取吸烟量信息
            cigarettes_per_day = self._extract_cigarettes_from_text(text)
            if cigarettes_per_day is not None:
                # 检查是否符合筛选条件
                meets_criterion = cigarettes_per_day > 5
                
                # 创建Observation资源
                observation = self._create_observation_resource(
                    patient_id, text, timestamp, cigarettes_per_day, meets_criterion
                )
                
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
                    if 0 <= cigarettes <= 100:  # 合理范围
                        return cigarettes
                except (ValueError, IndexError):
                    continue
        return None
    
    def _create_observation_resource(self, patient_id: str, text: str, 
                                   timestamp: str, cigarettes: int, meets_criterion: bool) -> Dict[str, Any]:
        """创建Observation资源"""
        return {
            "resourceType": "Observation",
            "id": str(uuid.uuid1()),
            "status": "final",
            "code": {
                "coding": [{
                    "system": "http://loinc.org",
                    "code": "72166-2",
                    "display": "Tobacco smoking status"
                }]
            },
            "subject": {"reference": f"Patient/{patient_id}"},
            "effectiveDateTime": timestamp,
            "valueQuantity": {
                "value": cigarettes,
                "unit": "支/天",
                "system": "http://unitsofmeasure.org",
                "code": "{cigarettes}/d"
            },
            "interpretation": [{
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                    "code": "POS" if meets_criterion else "NEG",
                    "display": "阳性" if meets_criterion else "阴性"
                }]
            }]
        }`,
        
        "血压>140/90mmHg": `# -*- coding: utf-8 -*-
"""
血压筛选NLP代码生成器
从中文医疗文档中提取血压相关信息并生成符合FHIR标准的Observation资源
筛选条件：血压>140/90mmHg
"""
import re
import uuid
from typing import List, Dict, Any, Optional

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        self.fhir_api_base = fhir_api_base
        
    def parse_clinical_text_to_fhir_bundle(self, patient_id: str, case_reports: List[Dict[str, str]], 
                                         ai_algorithm_type: str = "nlp") -> Dict[str, Any]:
        """
        从临床文本中解析血压信息并构建FHIR Bundle
        """
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", "")
            
            # 提取血压信息
            bp_result = self._extract_blood_pressure_from_text(text)
            if bp_result:
                systolic, diastolic = bp_result
                # 检查是否符合筛选条件
                meets_criterion = systolic > 140 or diastolic > 90
                
                # 创建Observation资源
                observation = self._create_blood_pressure_observation(
                    patient_id, text, timestamp, systolic, diastolic, meets_criterion
                )
                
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
    
    def _extract_blood_pressure_from_text(self, text: str) -> Optional[tuple]:
        """从文本中提取血压值"""
        patterns = [
            r'血压\\s*(\\d+)/(\\d+)\\s*mmHg',
            r'BP\\s*(\\d+)/(\\d+)',
            r'血压[:：]\\s*(\\d+)/(\\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    systolic = int(match.group(1))
                    diastolic = int(match.group(2))
                    if 50 <= systolic <= 300 and 30 <= diastolic <= 200:  # 合理范围
                        return (systolic, diastolic)
                except (ValueError, IndexError):
                    continue
        return None
    
    def _create_blood_pressure_observation(self, patient_id: str, text: str, 
                                         timestamp: str, systolic: int, diastolic: int, 
                                         meets_criterion: bool) -> Dict[str, Any]:
        """创建血压Observation资源"""
        return {
            "resourceType": "Observation",
            "id": str(uuid.uuid1()),
            "status": "final",
            "code": {
                "coding": [{
                    "system": "http://loinc.org",
                    "code": "85354-9",
                    "display": "Blood pressure panel"
                }]
            },
            "subject": {"reference": f"Patient/{patient_id}"},
            "effectiveDateTime": timestamp,
            "component": [
                {
                    "code": {
                        "coding": [{
                            "system": "http://loinc.org",
                            "code": "8480-6",
                            "display": "Systolic blood pressure"
                        }]
                    },
                    "valueQuantity": {
                        "value": systolic,
                        "unit": "mmHg",
                        "system": "http://unitsofmeasure.org",
                        "code": "mm[Hg]"
                    }
                },
                {
                    "code": {
                        "coding": [{
                            "system": "http://loinc.org",
                            "code": "8462-4",
                            "display": "Diastolic blood pressure"
                        }]
                    },
                    "valueQuantity": {
                        "value": diastolic,
                        "unit": "mmHg",
                        "system": "http://unitsofmeasure.org",
                        "code": "mm[Hg]"
                    }
                }
            ]
        }`
    };
    
    // 示例按钮点击事件
    exampleBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            const exampleText = this.getAttribute('data-example');
            clinicalQuery.value = exampleText;
            
            // 更新工作流程步骤
            updateWorkflowSteps(1);
        });
    });
    
    // 生成按钮点击事件
    generateBtn.addEventListener('click', function() {
        const query = clinicalQuery.value.trim();
        const emrText = emrData.value.trim();
        
        if (!query) {
            alert('请输入临床筛选标准');
            return;
        }
        
        // 显示加载状态
        codeLoading.classList.add('active');
        codeOutput.style.display = 'none';
        resultOutput.style.display = 'none';
        executeBtn.style.display = 'none';
        
        // 模拟API调用延迟
        setTimeout(() => {
            // 根据查询类型选择代码模板
            let codeTemplate = codeTemplates["年龄＜75岁"]; // 默认
            
            if (query.includes("吸烟") || query.includes("支")) {
                codeTemplate = codeTemplates["每日吸烟>5支"];
            } else if (query.includes("血压") || query.includes("mmHg")) {
                codeTemplate = codeTemplates["血压>140/90mmHg"];
            } else if (query.includes("年龄") || query.includes("岁")) {
                codeTemplate = codeTemplates["年龄＜75岁"];
            }
            
            // 更新生成的代码
            generatedCode.textContent = codeTemplate;
            
            // 隐藏加载状态，显示结果
            codeLoading.classList.remove('active');
            codeOutput.style.display = 'block';
            resultOutput.style.display = 'block';
            executeBtn.style.display = 'block';
            
            // 更新工作流程步骤
            updateWorkflowSteps(2);
            
            // 更新结果内容
            updateResultContent(query);
        }, 1500);
    });
    
    // 执行按钮点击事件
    executeBtn.addEventListener('click', function() {
        alert('演示版本：代码执行功能需要连接后端服务器。\n\n在实际部署中，这里会：\n1. 将生成的Python代码发送到后端\n2. 在安全沙盒中执行代码\n3. 解析EMR数据并生成FHIR Bundle\n4. 返回结构化结果');
        
        // 更新工作流程步骤
        updateWorkflowSteps(3);
        
        // 模拟执行完成后的步骤更新
        setTimeout(() => updateWorkflowSteps(4), 1000);
        setTimeout(() => updateWorkflowSteps(5), 2000);
    });
    
    // 复制代码按钮点击事件
    copyCodeBtn.addEventListener('click', function() {
        const codeText = generatedCode.textContent;
        
        // 使用现代Clipboard API
        navigator.clipboard.writeText(codeText).then(() => {
            const originalText = this.innerHTML;
            this.innerHTML = '<i class="fas fa-check"></i> 已复制';
            this.style.color = '#10b981';
            
            setTimeout(() => {
                this.innerHTML = originalText;
                this.style.color = '';
            }, 2000);
        }).catch(err => {
            console.error('复制失败:', err);
            alert('复制失败，请手动选择并复制代码');
        });
    });
    
    // 更新工作流程步骤
    function updateWorkflowSteps(activeStep) {
        workflowSteps.forEach((step, index) => {
            step.classList.remove('completed', 'active');
            
            if (index < activeStep - 1) {
                step.classList.add('completed');
            } else if (index === activeStep - 1) {
                step.classList.add('active');
            }
        });
    }
    
    // 更新结果内容
    function updateResultContent(query) {
        const resultItems = resultOutput.querySelectorAll('.result-item');
        
        if (query.includes("年龄") || query.includes("岁")) {
            // 年龄筛选结果
            resultItems[0].querySelector('.result-content').textContent = 
                `已成功生成针对"${query}"筛选条件的NLP解析代码。代码包含BERT模型集成、年龄提取规则和FHIR资源生成逻辑。`;
            
            resultItems[1].querySelector('.result-content').textContent = 
                '从4份病历中提取到3个年龄信息：65岁、68岁、80岁。其中2份病历符合筛选条件（年龄＜75岁）。';
        } else if (query.includes("吸烟") || query.includes("支")) {
            // 吸烟筛选结果
            resultItems[0].querySelector('.result-content').textContent = 
                `已成功生成针对"${query}"筛选条件的NLP解析代码。代码包含BERT模型集成、吸烟量提取规则和FHIR资源生成逻辑。`;
            
            resultItems[1].querySelector('.result-content').textContent = 
                '从4份病历中提取到1个吸烟量信息：每天20支。该患者符合筛选条件（每日吸烟>5支）。';
        } else if (query.includes("血压") || query.includes("mmHg")) {
            // 血压筛选结果
            resultItems[0].querySelector('.result-content').textContent = 
                `已成功生成针对"${query}"筛选条件的NLP解析代码。代码包含血压提取规则和FHIR Observation资源生成逻辑。`;
            
            resultItems[1].querySelector('.result-content').textContent = 
                '从4份病历中未提取到血压信息。请确保EMR数据中包含血压测量记录。';
        } else {
            // 通用结果
            resultItems[0].querySelector('.result-content').textContent = 
                `已成功生成针对"${query}"筛选条件的NLP解析代码。`;
            
            resultItems[1].querySelector('.result-content').textContent = 
                '请执行代码以分析EMR数据并查看具体提取结果。';
        }
    }
    
    // 初始化工作流程步骤
    updateWorkflowSteps(1);
    
    // 添加EMR数据验证
    emrData.addEventListener('input', function() {
        try {
            const jsonData = JSON.parse(this.value);
            if (Array.isArray(jsonData)) {
                this.style.borderColor = '#10b981';
            } else {
                this.style.borderColor = '#ef4444';
            }
        } catch (e) {
            this.style.borderColor = '#ef4444';
        }
    });
    
    // 添加键盘快捷键
    document.addEventListener('keydown', function(e) {
        // Ctrl+Enter 生成代码
        if (e.ctrlKey && e.key === 'Enter') {
            generateBtn.click();
        }
        
        // Ctrl+E 执行代码
        if (e.ctrlKey && e.key === 'e') {
            if (executeBtn.style.display !== 'none') {
                executeBtn.click();
            }
        }
    });
    
    // 添加页面加载时的动画效果
    setTimeout(() => {
        document.querySelectorAll('.card').forEach((card, index) => {
            card.style.opacity = '0';
            card.style.transform = 'translateY(20px)';
            
            setTimeout(() => {
                card.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
                card.style.opacity = '1';
                card.style.transform = 'translateY(0)';
            }, index * 100);
        });
    }, 100);
});
