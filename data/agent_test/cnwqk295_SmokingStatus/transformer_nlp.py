# -*- coding: utf-8 -*-
"""
吸烟状态NLP代码生成器
使用transformers.BertTokenizer配合基于规则的匹配实现
从中文医疗文档中提取吸烟相关信息并生成符合FHIR标准的Observation资源
"""
import re
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from transformers import BertTokenizer
# import torch
import numpy as np

class FHIRResourceBundleGenerator:
    def __init__(self, fhir_api_base: str):
        """
        初始化FHIR资源生成器
        
        Args:
            fhir_api_base: FHIR API基础URL
        """
        self.fhir_api_base = fhir_api_base
        
        # 初始化BERT tokenizer（使用中文BERT预训练模型）
        self.tokenizer = BertTokenizer.from_pretrained('bert-base-chinese')
        
        # 吸烟相关关键词（用于规则匹配）
        self.smoking_keywords = ["吸烟", "抽烟", "烟", "香烟", "烟草", "吸烟史", "抽烟史", "吸烟量", "抽烟量", "日吸烟", "日抽烟"]
        self.cessation_keywords = ["戒烟", "停止吸烟", "不吸烟", "禁烟", "戒除", "戒掉"]
        self.guarantee_keywords = ["保证", "确保", "承诺", "肯定", "一定", "可以", "能够", "不能", "无法", "难以"]
        self.negative_keywords = ["无", "不", "否认", "未", "拒绝", "戒", "禁", "从不", "不嗜", "无特殊", "没有", "从未"]
        
        # 数值提取模式
        self.cigarette_patterns = [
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
        
        # 戒烟保证模式
        self.guarantee_patterns = {
            "cannot-guarantee": [
                r'不能保证.*停止吸烟',
                r'不能保证.*戒烟',
                r'无法保证.*停止吸烟',
                r'无法保证.*戒烟',
                r'不能.*戒烟保证',
                r'无法.*戒烟保证',
                r'不能.*保证戒烟',
                r'无法.*保证戒烟',
                r'难以.*戒烟',
                r'困难.*戒烟',
                r'戒不了.*烟',
                r'戒不掉.*烟'
            ],
            "can-guarantee": [
                r'能保证.*停止吸烟',
                r'能保证.*戒烟',
                r'可以保证.*停止吸烟',
                r'可以保证.*戒烟',
                r'能.*戒烟保证',
                r'可以.*戒烟保证',
                r'能.*保证戒烟',
                r'可以.*保证戒烟',
                r'愿意.*戒烟',
                r'承诺.*戒烟',
                r'保证.*不吸烟'
            ]
        }
    
    def _bert_text_classification(self, text: str) -> Dict[str, float]:
        """
        使用BERT进行文本分类，判断文本是否包含吸烟相关信息
        
        Args:
            text: 输入文本
            
        Returns:
            分类概率字典
        """
        # 这里使用简化的BERT特征提取
        # 在实际应用中，可以加载预训练的吸烟分类模型
        tokens = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
        
        # 使用规则+BERT特征的综合方法
        # 1. 检查是否包含吸烟关键词
        has_smoking_keyword = any(keyword in text for keyword in self.smoking_keywords)
        
        # 2. 使用BERT tokenizer进行分词，检查是否有相关token
        tokenized = self.tokenizer.tokenize(text)
        smoking_tokens = set(self.tokenizer.tokenize(" ".join(self.smoking_keywords)))
        
        # 计算吸烟相关token的比例
        smoking_token_count = sum(1 for token in tokenized if token in smoking_tokens)
        smoking_token_ratio = smoking_token_count / max(len(tokenized), 1)
        
        # 3. 结合规则和BERT特征
        smoking_probability = 0.0
        if has_smoking_keyword:
            smoking_probability = 0.7 + 0.3 * smoking_token_ratio
        else:
            smoking_probability = 0.3 * smoking_token_ratio
        
        return {
            "smoking_related": smoking_probability,
            "has_smoking_keyword": float(has_smoking_keyword),
            "smoking_token_ratio": smoking_token_ratio
        }
    
    def _extract_relevant_sentence(self, text: str) -> str:
        """
        使用BERT tokenizer辅助提取最相关的句子
        
        Args:
            text: 原始文本
            
        Returns:
            最相关的句子
        """
        # 分割文本为句子
        sentences = re.split(r'[。！？；\n]', text)
        
        # 为每个句子计算吸烟相关度得分
        sentence_scores = []
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 3:  # 跳过太短的句子
                continue
                
            # 计算得分：关键词匹配 + BERT token相似度
            score = 0.0
            
            # 1. 关键词匹配得分
            keyword_score = sum(1 for keyword in self.smoking_keywords if keyword in sentence)
            keyword_score += sum(1 for keyword in self.cessation_keywords if keyword in sentence)
            keyword_score += sum(1 for keyword in self.guarantee_keywords if keyword in sentence)
            
            # 2. BERT token相似度
            tokenized_sentence = set(self.tokenizer.tokenize(sentence))
            smoking_tokens = set(self.tokenizer.tokenize(" ".join(self.smoking_keywords)))
            token_overlap = len(tokenized_sentence.intersection(smoking_tokens))
            
            score = keyword_score * 0.7 + token_overlap * 0.3
            sentence_scores.append((sentence, score))
        
        # 返回得分最高的句子
        if sentence_scores:
            best_sentence = max(sentence_scores, key=lambda x: x[1])
            return best_sentence[0]
        else:
            return text[:100] + "..." if len(text) > 100 else text
    
    def _extract_cigarettes_per_day(self, text: str) -> Optional[int]:
        """
        使用规则匹配提取每天吸烟支数
        
        Args:
            text: 文本内容
            
        Returns:
            每天吸烟支数，如果未找到则返回None
        """
        # 首先使用BERT tokenizer进行预处理，增强数字识别
        tokens = self.tokenizer.tokenize(text)
        token_text = " ".join(tokens)
        
        # 在tokenized文本中搜索模式
        for pattern in self.cigarette_patterns:
            # 在原始文本中搜索
            match = re.search(pattern, text)
            if match:
                try:
                    cigarettes = int(match.group(1))
                    return cigarettes
                except (ValueError, IndexError):
                    continue
            
            # 在tokenized文本中搜索（处理分词后的情况）
            token_match = re.search(pattern, token_text)
            if token_match:
                try:
                    cigarettes = int(token_match.group(1))
                    return cigarettes
                except (ValueError, IndexError):
                    continue
        
        # 如果没有匹配到模式，尝试使用更灵活的数字提取
        # 查找数字后面跟着"支"和"烟"相关词汇的情况
        number_pattern = r'(\d+)\s*支.*[烟抽]'
        match = re.search(number_pattern, text)
        if match:
            try:
                cigarettes = int(match.group(1))
                return cigarettes
            except (ValueError, IndexError):
                pass
        
        return None
    
    def _extract_cessation_guarantee(self, text: str) -> Optional[str]:
        """
        提取戒烟保证信息
        
        Args:
            text: 文本内容
            
        Returns:
            "can-guarantee" 或 "cannot-guarantee"，如果未找到则返回None
        """
        # 使用BERT tokenizer增强模式匹配
        tokens = self.tokenizer.tokenize(text)
        token_text = " ".join(tokens)
        
        # 检查否定上下文
        has_negative_context = False
        for neg_word in self.negative_keywords:
            if neg_word in text:
                # 检查否定词是否在戒烟相关词汇附近
                for cessation_word in self.cessation_keywords:
                    if cessation_word in text:
                        # 简单距离检查
                        neg_pos = text.find(neg_word)
                        cessation_pos = text.find(cessation_word)
                        if abs(neg_pos - cessation_pos) < 20:
                            has_negative_context = True
                            break
        
        # 匹配具体模式
        for guarantee_type, patterns in self.guarantee_patterns.items():
            for pattern in patterns:
                # 在原始文本中搜索
                if re.search(pattern, text):
                    return guarantee_type
                
                # 在tokenized文本中搜索
                if re.search(pattern, token_text):
                    return guarantee_type
        
        # 如果有否定上下文但没有明确保证，倾向于"cannot-guarantee"
        if has_negative_context:
            return "cannot-guarantee"
        
        return None
    
    def _analyze_smoking_context(self, text: str) -> Dict[str, Any]:
        """
        综合分析吸烟上下文
        
        Args:
            text: 文本内容
            
        Returns:
            吸烟上下文分析结果
        """
        # 使用BERT进行文本分类
        bert_result = self._bert_text_classification(text)
        
        # 提取相关信息
        cigarettes_per_day = self._extract_cigarettes_per_day(text)
        cessation_guarantee = self._extract_cessation_guarantee(text)
        relevant_sentence = self._extract_relevant_sentence(text)
        
        # 判断是否有吸烟史
        has_smoking_history = None
        if bert_result["smoking_related"] > 0.5:
            # 检查是否有否定词否定吸烟
            has_negative = any(neg_word in text for neg_word in self.negative_keywords)
            if has_negative:
                # 检查否定词是否在吸烟相关词汇附近
                smoking_context_negative = False
                for smoking_word in self.smoking_keywords:
                    if smoking_word in text:
                        for neg_word in self.negative_keywords:
                            if neg_word in text:
                                smoking_pos = text.find(smoking_word)
                                neg_pos = text.find(neg_word)
                                if abs(smoking_pos - neg_pos) < 15:
                                    smoking_context_negative = True
                                    break
                    if smoking_context_negative:
                        break
                
                if smoking_context_negative:
                    has_smoking_history = False
                else:
                    has_smoking_history = True
            else:
                has_smoking_history = True
        else:
            has_smoking_history = False
        
        return {
            "bert_classification": bert_result,
            "cigarettes_per_day": cigarettes_per_day,
            "cessation_guarantee": cessation_guarantee,
            "relevant_sentence": relevant_sentence,
            "has_smoking_history": has_smoking_history,
            "text_snippet": text[:150] + "..." if len(text) > 150 else text
        }
    
    def _create_smoking_observation(self, patient_id: str, text: str, timestamp: str, 
                                   analysis_result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        创建吸烟状态Observation资源
        
        Args:
            patient_id: 患者ID
            text: 原始文本
            timestamp: 时间戳
            analysis_result: 分析结果
            
        Returns:
            Observation资源字典，如果无效则返回None
        """
        # 检查是否有有效信息
        has_valid_info = (
            analysis_result["cigarettes_per_day"] is not None or
            analysis_result["cessation_guarantee"] is not None or
            analysis_result["has_smoking_history"] is True
        )
        
        if not has_valid_info:
            return None
        
        observation_id = str(uuid.uuid1())
        
        # 构建基础Observation
        observation = {
            "resourceType": "Observation",
            "id": observation_id,
            "meta": {
                "profile": [
                    "http://localhost:3456/api/terminology/Profile/cnwqk295-smokingstatus"
                ]
            },
            "text": {
                "status": "generated",
                "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\">相关文本：{analysis_result['relevant_sentence']}<br/>BERT分类置信度：{analysis_result['bert_classification']['smoking_related']:.2f}</div>"
            },
            "status": "final",
            "code": {
                "coding": [
                    {
                        "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk295-smokingcs",
                        "code": "smoking-status-detail",
                        "display": "吸烟状态详细"
                    }
                ],
                "text": "吸烟状态详细"
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "effectivePeriod": {
                "start": timestamp,
                "end": timestamp
            },
            "component": []
        }
        
        # 添加每天吸烟支数组件
        if analysis_result["cigarettes_per_day"] is not None:
            cigarettes_component = {
                "code": {
                    "coding": [
                        {
                            "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk295-smokingcs",
                            "code": "number-of-cigarettes-per-day",
                            "display": "每天吸烟支数"
                        }
                    ],
                    "text": "每天吸烟支数"
                },
                "valueQuantity": {
                    "value": analysis_result["cigarettes_per_day"],
                    "unit": "支/天",
                    "system": "http://unitsofmeasure.org",
                    "code": "{cigarettes}/d"
                }
            }
            observation["component"].append(cigarettes_component)
        
        # 添加戒烟保证组件
        if analysis_result["cessation_guarantee"] is not None:
            guarantee_display = "能保证停止吸烟" if analysis_result["cessation_guarantee"] == "can-guarantee" else "不能保证停止吸烟"
            
            guarantee_component = {
                "code": {
                    "coding": [
                        {
                            "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk295-smokingcs",
                            "code": "smoking-cessation-guarantee",
                            "display": "戒烟保证"
                        }
                    ],
                    "text": "戒烟保证"
                },
                "valueCodeableConcept": {
                    "coding": [
                        {
                            "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk295-guaranteecs",
                            "code": analysis_result["cessation_guarantee"],
                            "display": guarantee_display
                        }
                    ],
                    "text": guarantee_display
                }
            }
            observation["component"].append(guarantee_component)
        
        # 如果没有具体数值但有吸烟史，添加一个通用组件
        if (analysis_result["cigarettes_per_day"] is None and 
            analysis_result["cessation_guarantee"] is None and
            analysis_result["has_smoking_history"] is True):
            
            # 添加吸烟史状态组件
            history_component = {
                "code": {
                    "coding": [
                        {
                            "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk295-smokingcs",
                            "code": "smoking-status-detail",
                            "display": "吸烟状态详细"
                        }
                    ],
                    "text": "吸烟状态详细"
                },
                "valueString": "有吸烟史（具体数量未明确）"
            }
            observation["component"].append(history_component)
        
        return observation
    
    def parse_clinical_text_to_fhir_bundle(self, patient_id: str, case_reports: List[Dict[str, str]], 
                                         ai_algorithm_type: str = "nlp") -> Dict[str, Any]:
        """
        从临床文本中解析吸烟状态信息并构建FHIR Bundle
        
        Args:
            patient_id: 患者资源ID
            case_reports: 临床报告列表，每个报告包含timestamp、topic和text字段
            ai_algorithm_type: 算法类型，默认为nlp
            
        Returns:
            FHIR Bundle资源包，包含生成的Observation资源
        """
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            
            # 分析吸烟上下文
            analysis_result = self._analyze_smoking_context(text)
            
            # 创建Observation资源
            observation = self._create_smoking_observation(patient_id, text, timestamp, analysis_result)
            
            if observation:
                entries.append({
                    "resource": observation,
                    "request": {
                        "method": "POST",
                        "url": "Observation"
                    }
                })
        
        # 构建Bundle
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "total": len(entries),
            "entry": entries
        }
        
        return bundle


# 测试代码
if __name__ == "__main__":
    # 示例测试
    generator = FHIRResourceBundleGenerator("http://localhost:3456/api/fhir/baseDstu3")
    
    # 测试用例
    test_case_reports = [
        {
            "text": "患者有吸烟史，每天吸烟约10支，不能保证试验期间停止吸烟。",
            "timestamp": "2023-10-15T08:30:00Z",
            "topic": "吸烟史"
        },
        {
            "text": "患者有吸烟史，每天吸烟1314支，不愿意停止吸烟。",
            "timestamp": "2023-10-15T09:00:00Z",
            "topic": "个人史"
        },
        {
            "text": "患者吸烟20年，每天吸烟15支，愿意戒烟。",
            "timestamp": "2023-10-15T10:00:00Z",
            "topic": "吸烟史"
        }
    ]
    
    patient_id = "test-patient-123"
    
    # 生成FHIR Bundle
    bundle = generator.parse_clinical_text_to_fhir_bundle(patient_id, test_case_reports)
    
    # 打印结果
    print("生成的FHIR Bundle:")
    print(f"Bundle类型: {bundle['type']}")
    print(f"资源数量: {bundle['total']}")
    
    for i, entry in enumerate(bundle.get('entry', [])):
        print(f"\n资源 {i+1}:")
        resource = entry['resource']
        print(f"  资源类型: {resource['resourceType']}")
        print(f"  资源ID: {resource['id']}")
        
        if 'component' in resource:
            for comp in resource['component']:
                code_text = comp['code']['text']
                if 'valueQuantity' in comp:
                    value = comp['valueQuantity']['value']
                    unit = comp['valueQuantity']['unit']
                    print(f"  {code_text}: {value} {unit}")
                elif 'valueCodeableConcept' in comp:
                    value_text = comp['valueCodeableConcept']['text']
                    print(f"  {code_text}: {value_text}")
                elif 'valueString' in comp:
                    value = comp['valueString']
                    print(f"  {code_text}: {value}")
    
    print("\n测试完成！")