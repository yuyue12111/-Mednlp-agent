#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
医学NLP代码生成引擎
基于模板的代码生成系统，集成BERT分词器和规则匹配
"""

import os
import re
import json
from typing import List, Dict, Any, Optional
from datetime import datetime

class CodeGenerator:
    """代码生成器类"""
    
    def __init__(self):
        """初始化代码生成器"""
        self.templates = self._load_templates()
        self.keyword_libraries = self._load_keyword_libraries()
        
    def _load_templates(self) -> Dict[str, str]:
        """加载代码模板"""
        templates = {
            "age": self._get_age_template(),
            "smoking": self._get_smoking_template(),
            "surgery": self._get_surgery_template(),
            "generic": self._get_generic_template()
        }
        return templates
    
    def _load_keyword_libraries(self) -> Dict[str, List[str]]:
        """加载关键词库"""
        return {
            "age_keywords": ["年龄", "岁", "周岁", "年纪", "龄"],
            "smoking_keywords": ["吸烟", "抽烟", "烟", "香烟", "烟草", "吸烟史", "抽烟史", "吸烟量", "抽烟量", "日吸烟", "日抽烟"],
            "cessation_keywords": ["戒烟", "停止吸烟", "不吸烟", "禁烟", "戒除", "戒掉"],
            "surgery_keywords": ["手术", "切除术", "治疗", "操作", "术", "外科", "开刀"],
            "anus_keywords": ["肛门", "肛", "痔", "瘘", "肛瘘", "痔疮", "肛周", "直肠"],
            "negative_keywords": ["无", "不", "否认", "未", "拒绝", "戒", "禁", "从不", "不嗜", "无特殊", "没有", "从未"]
        }
    
    def generate_nlp_code(self, clinical_query: str, problem_type: str = "age", 
                         emr_data: List[Dict] = None) -> Dict[str, Any]:
        """
        生成NLP代码
        
        Args:
            clinical_query: 临床查询条件
            problem_type: 问题类型 (age, smoking, surgery, etc.)
            emr_data: 模拟EMR数据
            
        Returns:
            生成的代码和元数据
        """
        # 确定使用哪个模板
        template_type = problem_type if problem_type in self.templates else "generic"
        
        # 解析临床查询条件
        parsed_query = self._parse_clinical_query(clinical_query, problem_type)
        
        # 生成代码
        code_template = self.templates[template_type]
        generated_code = self._fill_template(code_template, parsed_query, clinical_query, emr_data)
        
        # 生成元数据
        metadata = {
            "clinical_query": clinical_query,
            "problem_type": problem_type,
            "template_type": template_type,
            "parsed_query": parsed_query,
            "generated_at": datetime.now().isoformat(),
            "code_length": len(generated_code)
        }
        
        return {
            "code": generated_code,
            "metadata": metadata
        }
    
    def _parse_clinical_query(self, query: str, problem_type: str) -> Dict[str, Any]:
        """解析临床查询条件"""
        parsed = {
            "original_query": query,
            "problem_type": problem_type,
            "keywords": [],
            "patterns": [],
            "threshold": None,
            "unit": None
        }
        
        if problem_type == "age":
            # 解析年龄查询，如"年龄＜75岁"
            match = re.search(r'年龄\s*[<＜]\s*(\d+)\s*岁', query)
            if match:
                parsed["threshold"] = int(match.group(1))
                parsed["unit"] = "岁"
                parsed["comparison"] = "<"
            
            # 添加年龄关键词
            parsed["keywords"] = self.keyword_libraries["age_keywords"]
            
            # 添加年龄模式
            parsed["patterns"] = [
                r'年龄\s*(\d+)\s*岁',
                r'(\d+)\s*岁',
                r'年龄[:：]\s*(\d+)'
            ]
            
        elif problem_type == "smoking":
            # 解析吸烟查询，如"每日吸烟＞5支"
            match = re.search(r'每日?吸烟\s*[>＞]\s*(\d+)\s*支', query)
            if match:
                parsed["threshold"] = int(match.group(1))
                parsed["unit"] = "支/天"
                parsed["comparison"] = ">"
            
            # 添加吸烟关键词
            parsed["keywords"] = self.keyword_libraries["smoking_keywords"]
            parsed["cessation_keywords"] = self.keyword_libraries["cessation_keywords"]
            parsed["negative_keywords"] = self.keyword_libraries["negative_keywords"]
            
            # 添加吸烟模式
            parsed["patterns"] = [
                r'吸烟\s*(\d+)\s*支/天',
                r'吸烟\s*(\d+)\s*支每天',
                r'每天吸烟\s*(\d+)\s*支',
                r'日吸烟量\s*(\d+)\s*支',
                r'吸烟量\s*(\d+)\s*支/天',
                r'吸烟\s*(\d+)\s*支/d',
                r'抽烟\s*(\d+)\s*支/天',
                r'每天抽烟\s*(\d+)\s*支',
                r'吸烟\s*约?\s*(\d+)\s*支',
                r'吸烟\s*(\d+)\s*支左右',
                r'吸烟\s*(\d+)\s*支/日',
                r'(\d+)\s*支/天.*烟',
                r'烟.*(\d+)\s*支/天'
            ]
            
        elif problem_type == "surgery":
            # 解析手术查询，如"肛门手术患者"
            if "肛门" in query or "肛" in query:
                parsed["surgery_type"] = "肛门手术"
                parsed["keywords"] = self.keyword_libraries["surgery_keywords"] + self.keyword_libraries["anus_keywords"]
            else:
                parsed["surgery_type"] = "手术"
                parsed["keywords"] = self.keyword_libraries["surgery_keywords"]
            
            # 添加手术模式
            parsed["patterns"] = [
                r'行(.+?)手术',
                r'接受(.+?)手术',
                r'进行(.+?)手术',
                r'(.+?)切除术',
                r'(.+?)治疗'
            ]
        
        return parsed
    
    def _fill_template(self, template: str, parsed_query: Dict, clinical_query: str, 
                      emr_data: List[Dict] = None) -> str:
        """填充代码模板"""
        # 准备填充数据
        fill_data = {
            "clinical_query": clinical_query,
            "problem_type": parsed_query["problem_type"],
            "keywords_json": json.dumps(parsed_query.get("keywords", []), ensure_ascii=False),
            "patterns_json": json.dumps(parsed_query.get("patterns", []), ensure_ascii=False),
            "threshold": parsed_query.get("threshold", "None"),
            "unit": json.dumps(parsed_query.get("unit", ""), ensure_ascii=False),
            "comparison": json.dumps(parsed_query.get("comparison", ""), ensure_ascii=False),
            "test_data_json": json.dumps(emr_data or self._get_default_test_data(parsed_query["problem_type"]), ensure_ascii=False)
        }
        
        # 填充模板
        code = template
        for key, value in fill_data.items():
            placeholder = f"{{{{{key}}}}}"
            code = code.replace(placeholder, str(value))
        
        return code
    
    def _get_default_test_data(self, problem_type: str) -> List[Dict]:
        """获取默认测试数据"""
        if problem_type == "age":
            return [
                {
                    "text": "患者男性，65岁，因反复咳嗽、咳痰10年入院。",
                    "timestamp": "2023-10-15T08:30:00Z",
                    "topic": "主诉"
                },
                {
                    "text": "患者基本信息：年龄68岁，性别男。",
                    "timestamp": "2023-10-15T09:00:00Z",
                    "topic": "基本信息"
                },
                {
                    "text": "患者80岁，有高血压病史。",
                    "timestamp": "2023-10-15T10:00:00Z",
                    "topic": "既往史"
                }
            ]
        elif problem_type == "smoking":
            return [
                {
                    "text": "患者吸烟20支/天，已有10年吸烟史。",
                    "timestamp": "2023-10-15T08:30:00Z",
                    "topic": "生活习惯"
                },
                {
                    "text": "患者自述每日吸烟15支。",
                    "timestamp": "2023-10-15T09:00:00Z",
                    "topic": "个人史"
                },
                {
                    "text": "患者不吸烟。",
                    "timestamp": "2023-10-15T10:00:00Z",
                    "topic": "吸烟史"
                }
            ]
        elif problem_type == "surgery":
            return [
                {
                    "text": "患者因痔疮行手术治疗。",
                    "timestamp": "2023-10-15T08:30:00Z",
                    "topic": "手术史"
                },
                {
                    "text": "患者接受肛门瘘管切除术。",
                    "timestamp": "2023-10-15T09:00:00Z",
                    "topic": "治疗记录"
                }
            ]
        else:
            return [
                {
                    "text": "患者基本信息。",
                    "timestamp": "2023-10-15T08:30:00Z",
                    "topic": "基本信息"
                }
            ]
    
    def _get_age_template(self) -> str:
        """获取年龄筛选代码模板"""
        return '''# -*- coding: utf-8 -*-
"""
年龄筛选NLP代码生成器
筛选条件：{{clinical_query}}
使用transformers.BertTokenizer配合基于规则的匹配实现
"""

import re
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from transformers import BertTokenizer

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str = "http://localhost:3456/api/fhir/baseDstu3"):
        """
        初始化FHIR资源生成器
        
        Args:
            fhir_api_base: FHIR API基础URL
        """
        self.fhir_api_base = fhir_api_base
        
        # 初始化BERT tokenizer（使用中文BERT预训练模型）
        self.tokenizer = BertTokenizer.from_pretrained('bert-base-chinese')
        
        # 年龄相关关键词
        self.age_keywords = {{keywords_json}}
        
        # 数值提取模式
        self.age_patterns = {{patterns_json}}
        
        # 筛选条件
        self.age_threshold = {{threshold}}  # 年龄阈值
        self.age_unit = {{unit}}  # 年龄单位
        self.comparison = {{comparison}}  # 比较运算符
    
    def parse_clinical_text_to_fhir_bundle(self, patient_id: str, case_reports: List[Dict[str, str]], 
                                          ai_algorithm_type: str = "nlp") -> Dict[str, Any]:
        """
        从临床文本中解析年龄信息并构建FHIR Bundle
        
        Args:
            patient_id: 患者ID
            case_reports: 病历报告列表
            ai_algorithm_type: 算法类型（默认nlp）
            
        Returns:
            FHIR Bundle字典
        """
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            topic = report.get("topic", "")
            
            # 提取年龄信息
            age_info = self._extract_age_from_text(text)
            if age_info:
                age, confidence = age_info
                
                # 检查是否符合筛选条件
                meets_criterion = self._check_age_criterion(age)
                
                # 提取最相关句子
                relevant_sentence = self._extract_relevant_sentence(text)
                
                # 创建Observation资源
                observation = self._create_age_observation_resource(
                    patient_id, relevant_sentence, timestamp, age, 
                    confidence, meets_criterion, topic
                )
                
                if observation:
                    entries.append({
                        "resource": observation,
                        "request": {"method": "POST", "url": "Observation"}
                    })
        
        # 构建Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }
        
        return bundle
    
    def _extract_age_from_text(self, text: str) -> Optional[tuple]:
        """
        从文本中提取年龄
        
        Args:
            text: 输入文本
            
        Returns:
            (年龄, 置信度) 或 None
        """
        # 方法1：使用正则表达式匹配
        for pattern in self.age_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    age = int(match.group(1))
                    if 0 <= age <= 150:  # 合理的年龄范围
                        return age, 0.9  # 高置信度
                except (ValueError, IndexError):
                    continue
        
        # 方法2：使用BERT tokenizer进行语义分析
        tokens = self.tokenizer.tokenize(text)
        age_tokens = set(self.tokenizer.tokenize(" ".join(self.age_keywords)))
        
        # 计算年龄相关token的比例
        age_token_count = sum(1 for token in tokens if token in age_tokens)
        age_token_ratio = age_token_count / max(len(tokens), 1)
        
        # 检查是否包含年龄关键词
        has_age_keyword = any(keyword in text for keyword in self.age_keywords)
        
        if has_age_keyword and age_token_ratio > 0.1:
            # 尝试提取数字
            number_matches = re.findall(r'\d+', text)
            for num_str in number_matches:
                try:
                    age = int(num_str)
                    if 0 <= age <= 150:
                        # 基于token比例的置信度
                        confidence = 0.5 + age_token_ratio * 0.3
                        return age, min(confidence, 0.8)
                except ValueError:
                    continue
        
        return None
    
    def _check_age_criterion(self, age: int) -> bool:
        """检查年龄是否符合筛选条件"""
        if self.comparison == "<":
            return age < self.age_threshold
        elif self.comparison == ">":
            return age > self.age_threshold
        elif self.comparison == "<=":
            return age <= self.age_threshold
        elif self.comparison == ">=":
            return age >= self.age_threshold
        else:
            return age == self.age_threshold
    
    def _extract_relevant_sentence(self, text: str) -> str:
        """
        提取与年龄最相关的句子
        
        Args:
            text: 输入文本
            
        Returns:
            最相关的句子
        """
        # 简单句子分割（中文句号、问号、感叹号）
        sentences = re.split(r'[。！？]', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return text
        
        # 计算每个句子的相关性得分
        sentence_scores = []
        for sentence in sentences:
            # 1. 关键词匹配得分
            keyword_score = sum(1 for keyword in self.age_keywords if keyword in sentence)
            
            # 2. token相似度
            tokenized_sentence = set(self.tokenizer.tokenize(sentence))
            age_tokens = set(self.tokenizer.tokenize(" ".join(self.age_keywords)))
            token_overlap = len(tokenized_sentence.intersection(age_tokens))
            
            # 3. 数字存在得分
            has_number = bool(re.search(r'\d+', sentence))
            
            # 综合得分
            score = keyword_score * 0.5 + token_overlap * 0.3 + (1.0 if has_number else 0.0) * 0.2
            sentence_scores.append((sentence, score))
        
        # 返回得分最高的句子
        if sentence_scores:
            best_sentence = max(sentence_scores, key=lambda x: x[1])
            return best_sentence[0]
        
        return sentences[0]
    
    def _create_age_observation_resource(self, patient_id: str, text: str, timestamp: str, 
                                        age: int, confidence: float, meets_criterion: bool, 
                                        topic: str) -> Dict[str, Any]:
        """创建年龄Observation资源"""
        resource_id = str(uuid.uuid4())
        
        return {
            "resourceType": "Observation",
            "id": resource_id,
            "meta": {
                "profile": ["http://hl7.org/fhir/StructureDefinition/vitalsigns"]
            },
            "text": {
                "status": "generated",
                "div": f"<div>年龄筛选分析: {age}{self.age_unit}, 符合条件: {'是' if meets_criterion else '否'}, 来源: {topic}</div>"
            },
            "status": "final",
            "category": [{
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                    "code": "vital-signs",
                    "display": "生命体征"
                }]
            }],
            "code": {
                "coding": [{
                    "system": "http://loinc.org",
                    "code": "30525-0",
                    "display": "