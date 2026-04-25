# -*- coding: utf-8 -*-
"""
择期行胸腔镜肺切除术NLP代码生成器
使用transformers.BertTokenizer配合基于规则的匹配实现
从中文医疗文档中提取择期胸腔镜肺切除术信息并生成符合FHIR标准的Procedure资源
"""
import re
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from transformers import BertTokenizer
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
        
        # 手术相关关键词（用于规则匹配）
        self.procedure_keywords = ["手术", "切除", "切除术", "肺切除", "肺叶切除", "胸腔镜", "微创", "外科", "操作", "治疗"]
        self.priority_keywords = ["择期", "计划", "非急诊", "常规", "预定", "安排", "选择性"]
        self.approach_keywords = ["胸腔镜", "腔镜", "微创", "内窥镜", "镜下手", "胸腔镜下"]
        self.lung_keywords = ["肺", "肺部", "肺叶", "肺组织", "肺脏", "呼吸器官"]
        self.anesthesia_keywords = ["全麻", "全身麻醉", "麻醉", "麻药", "镇静"]
        
        # 否定关键词
        self.negative_keywords = ["无", "不", "否认", "未", "拒绝", "禁", "从不", "不嗜", "无特殊", "没有", "从未", "非", "否"]
        
        # 数值提取模式（手术日期等）
        self.date_patterns = [
            r'于(\d{4})年(\d{1,2})月(\d{1,2})日',
            r'于(\d{4})-(\d{1,2})-(\d{1,2})',
            r'于(\d{4})/(\d{1,2})/(\d{1,2})',
            r'日期[:：]?\s*(\d{4})年(\d{1,2})月(\d{1,2})日',
            r'计划(\d{4})年(\d{1,2})月(\d{1,2})日'
        ]
    
    def _bert_text_classification(self, text: str) -> Dict[str, float]:
        """
        使用BERT进行文本分类，判断文本是否包含择期胸腔镜肺切除术相关信息
        
        Args:
            text: 输入文本
            
        Returns:
            分类概率字典
        """
        # 使用BERT tokenizer进行特征提取
        tokens = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
        
        # 使用规则+BERT特征的综合方法
        # 1. 检查是否包含手术关键词
        has_procedure_keyword = any(keyword in text for keyword in self.procedure_keywords)
        has_lung_keyword = any(keyword in text for keyword in self.lung_keywords)
        has_priority_keyword = any(keyword in text for keyword in self.priority_keywords)
        has_approach_keyword = any(keyword in text for keyword in self.approach_keywords)
        
        # 2. 使用BERT tokenizer进行分词，检查是否有相关token
        tokenized = self.tokenizer.tokenize(text)
        
        # 创建相关token集合
        procedure_tokens = set(self.tokenizer.tokenize(" ".join(self.procedure_keywords)))
        lung_tokens = set(self.tokenizer.tokenize(" ".join(self.lung_keywords)))
        priority_tokens = set(self.tokenizer.tokenize(" ".join(self.priority_keywords)))
        approach_tokens = set(self.tokenizer.tokenize(" ".join(self.approach_keywords)))
        
        # 计算相关token的比例
        procedure_token_count = sum(1 for token in tokenized if token in procedure_tokens)
        lung_token_count = sum(1 for token in tokenized if token in lung_tokens)
        priority_token_count = sum(1 for token in tokenized if token in priority_tokens)
        approach_token_count = sum(1 for token in tokenized if token in approach_tokens)
        
        total_tokens = max(len(tokenized), 1)
        
        # 3. 结合规则和BERT特征计算概率
        base_probability = 0.0
        
        # 必须包含肺和手术相关词汇
        if has_procedure_keyword and has_lung_keyword:
            base_probability = 0.5
            
            # 增加择期和胸腔镜的权重
            if has_priority_keyword:
                base_probability += 0.2
            if has_approach_keyword:
                base_probability += 0.2
                
            # 增加BERT token比例的权重
            token_ratio = (procedure_token_count + lung_token_count + 
                          priority_token_count + approach_token_count) / (total_tokens * 4)
            base_probability += 0.1 * token_ratio
        
        # 检查否定上下文（降低概率）
        has_negative_context = any(neg_word in text for neg_word in self.negative_keywords)
        if has_negative_context:
            # 检查否定词是否在关键信息附近
            negative_impact = 0.0
            for neg_word in self.negative_keywords:
                if neg_word in text:
                    # 检查否定词是否在手术相关词汇附近
                    for keyword in self.procedure_keywords + self.lung_keywords:
                        if keyword in text:
                            neg_pos = text.find(neg_word)
                            keyword_pos = text.find(keyword)
                            if abs(neg_pos - keyword_pos) < 20:
                                negative_impact += 0.2
                                break
            
            base_probability = max(0.0, base_probability - min(negative_impact, 0.5))
        
        return {
            "procedure_related": min(1.0, base_probability),
            "has_procedure_keyword": float(has_procedure_keyword),
            "has_lung_keyword": float(has_lung_keyword),
            "has_priority_keyword": float(has_priority_keyword),
            "has_approach_keyword": float(has_approach_keyword),
            "procedure_token_ratio": procedure_token_count / total_tokens,
            "lung_token_ratio": lung_token_count / total_tokens
        }
    
    def _extract_relevant_sentence(self, text: str) -> str:
        """
        使用BERT tokenizer辅助提取最相关的句子
        
        Args:
            text: 原始文本
            
        Returns:
            最相关的句子（筛选后与问题关系最强的部分）
        """
        # 分割文本为句子
        sentences = re.split(r'[。！？；\n]', text)
        
        # 为每个句子计算相关度得分
        sentence_scores = []
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 3:  # 跳过太短的句子
                continue
                
            # 计算得分：关键词匹配 + BERT token相似度
            score = 0.0
            
            # 1. 关键词匹配得分
            keyword_score = 0.0
            for keyword_list, weight in [
                (self.procedure_keywords, 1.0),
                (self.lung_keywords, 1.0),
                (self.priority_keywords, 1.5),  # 择期权重更高
                (self.approach_keywords, 1.5)   # 胸腔镜权重更高
            ]:
                for keyword in keyword_list:
                    if keyword in sentence:
                        keyword_score += weight
                        break  # 每个列表只加一次分
            
            # 2. BERT token相似度
            tokenized_sentence = set(self.tokenizer.tokenize(sentence))
            
            # 创建相关token集合
            procedure_tokens = set(self.tokenizer.tokenize(" ".join(self.procedure_keywords)))
            lung_tokens = set(self.tokenizer.tokenize(" ".join(self.lung_keywords)))
            priority_tokens = set(self.tokenizer.tokenize(" ".join(self.priority_keywords)))
            approach_tokens = set(self.tokenizer.tokenize(" ".join(self.approach_keywords)))
            
            # 计算token重叠
            token_overlap = (
                len(tokenized_sentence.intersection(procedure_tokens)) +
                len(tokenized_sentence.intersection(lung_tokens)) +
                len(tokenized_sentence.intersection(priority_tokens)) +
                len(tokenized_sentence.intersection(approach_tokens))
            )
            
            # 3. 句子长度惩罚（避免过长的句子）
            length_penalty = min(1.0, 50.0 / max(len(sentence), 1))
            
            score = keyword_score * 0.6 + token_overlap * 0.3 + length_penalty * 0.1
            sentence_scores.append((sentence, score))
        
        # 返回得分最高的句子
        if sentence_scores:
            best_sentence = max(sentence_scores, key=lambda x: x[1])
            if best_sentence[1] > 0.5:  # 只有得分足够高才返回
                return best_sentence[0]
        
        # 如果没有高得分的句子，返回包含关键信息的部分
        # 查找包含关键信息的片段
        for sentence in sentences:
            sentence = sentence.strip()
            if any(keyword in sentence for keyword in self.procedure_keywords) and \
               any(keyword in sentence for keyword in self.lung_keywords):
                return sentence
        
        # 最后返回前100个字符
        return text[:100] + "..." if len(text) > 100 else text
    
    def _extract_procedure_details(self, text: str) -> Dict[str, Any]:
        """
        从文本中提取手术详细信息
        
        Args:
            text: 文本内容
            
        Returns:
            手术详细信息字典
        """
        result = {
            "has_procedure": False,
            "priority": None,  # elective/urgent/emergency
            "approach": None,  # thoracoscopic/open
            "procedure_type": None,  # pulmonary-lobectomy/other
            "body_site": None,  # lung
            "anesthesia_type": None,  # general/regional/local
            "scheduled_date": None
        }
        
        # 使用BERT分类结果
        bert_result = self._bert_text_classification(text)
        
        if bert_result["procedure_related"] < 0.3:
            return result
            
        result["has_procedure"] = True
        result["body_site"] = "lung"
        
        # 提取手术优先级
        if any(keyword in text for keyword in self.priority_keywords):
            result["priority"] = "elective"
        elif "急诊" in text or "紧急" in text:
            result["priority"] = "emergency"
        elif "限期" in text or "urgent" in text:
            result["priority"] = "urgent"
        
        # 提取手术入路
        if any(keyword in text for keyword in self.approach_keywords):
            result["approach"] = "thoracoscopic"
        elif "开胸" in text or "开放" in text or "传统" in text:
            result["approach"] = "open"
        
        # 提取手术类型
        if "肺切除" in text or "肺叶切除" in text:
            result["procedure_type"] = "pulmonary-lobectomy"
        elif "肺" in text and ("切除" in text or "手术" in text):
            result["procedure_type"] = "pulmonary-lobectomy"  # 默认为肺切除术
        
        # 提取麻醉类型
        if any(keyword in text for keyword in self.anesthesia_keywords):
            result["anesthesia_type"] = "general"
        
        # 提取计划手术日期
        for pattern in self.date_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    year = int(match.group(1))
                    month = int(match.group(2))
                    day = int(match.group(3))
                    result["scheduled_date"] = f"{year:04d}-{month:02d}-{day:02d}"
                    break
                except (ValueError, IndexError):
                    continue
        
        return result
    
    def _create_procedure_resource(self, patient_id: str, relevant_text: str, 
                                 procedure_details: Dict[str, Any], timestamp: str,
                                 bert_confidence: float) -> Dict[str, Any]:
        """
        创建符合Profile的Procedure资源
        
        Args:
            patient_id: 患者ID
            relevant_text: 相关文本（筛选后与问题关系最强的部分）
            procedure_details: 手术详细信息
            timestamp: 时间戳
            bert_confidence: BERT分类置信度
            
        Returns:
            Procedure资源字典
        """
        procedure_id = str(uuid.uuid1())
        
        # 构建基础Procedure资源
        procedure = {
            "resourceType": "Procedure",
            "id": procedure_id,
            "meta": {
                "profile": [
                    "http://localhost:3456/api/terminology/Profile/cnwqk85-lung-resection"
                ]
            },
            "text": {
                "status": "generated",
                "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\">相关文本：{relevant_text}<br/>BERT置信度：{bert_confidence:.2f}</div>"
            },
            "status": "planned",
            "category": {
                "coding": [{
                    "system": "http://snomed.info/sct",
                    "code": "387713003",
                    "display": "Surgical procedure"
                }]
            },
            "code": {
                "coding": [{
                    "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk85-procedure-codes",
                    "code": "pulmonary-lobectomy",
                    "display": "肺切除术"
                }]
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "bodySite": [{
                "coding": [{
                    "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk85-body-site-codes",
                    "code": "lung",
                    "display": "肺"
                }]
            }],
            "extension": []
        }
        
        # 添加手术优先级扩展
        if procedure_details["priority"]:
            priority_extension = {
                "url": "http://localhost:3456/api/terminology/StructureDefinition/cnwqk85-procedure-priority",
                "valueCodeableConcept": {
                    "coding": [{
                        "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk85-priority-codes",
                        "code": procedure_details["priority"],
                        "display": "择期手术" if procedure_details["priority"] == "elective" else "急诊手术"
                    }]
                }
            }
            procedure["extension"].append(priority_extension)
        
        # 添加手术入路扩展
        if procedure_details["approach"]:
            approach_extension = {
                "url": "http://localhost:3456/api/terminology/StructureDefinition/cnwqk85-surgical-approach",
                "valueCodeableConcept": {
                    "coding": [{
                        "system": "http://localhost:3456/api/terminology/CodeSystem/cnwqk85-approach-codes",
                        "code": procedure_details["approach"],
                        "display": "胸腔镜" if procedure_details["approach"] == "thoracoscopic" else "开放手术"
                    }]
                }
            }
            procedure["extension"].append(approach_extension)
        
        # 添加计划日期（如果可用）
        if procedure_details["scheduled_date"]:
            procedure["performedPeriod"] = {
                "start": procedure_details["scheduled_date"]
            }
        elif timestamp:
            procedure["performedPeriod"] = {
                "start": timestamp
            }
        
        return procedure
    
    def parse_clinical_text_to_fhir_bundle(self, patient_id: str, case_reports: List[Dict[str, str]], 
                                         ai_algorithm_type: str = "nlp") -> Dict[str, Any]:
        """
        从临床文本中解析择期胸腔镜肺切除术信息并构建FHIR Bundle
        
        Args:
            patient_id: 患者资源ID
            case_reports: 临床报告列表，每个报告包含timestamp、topic和text字段
            ai_algorithm_type: 算法类型，默认为nlp
            
        Returns:
            FHIR Bundle资源包，包含生成的Procedure资源
        """
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            
            # 使用BERT进行文本分类
            bert_result = self._bert_text_classification(text)
            bert_confidence = bert_result["procedure_related"]
            
            # 提取相关文本（筛选后与问题关系最强的部分）
            relevant_text = self._extract_relevant_sentence(text)
            
            # 提取手术详细信息
            procedure_details = self._extract_procedure_details(text)
            
            # 只有当符合择期胸腔镜肺切除术条件且BERT置信度足够高时才创建资源
            if (procedure_details["has_procedure"] and 
                procedure_details["priority"] == "elective" and 
                procedure_details["approach"] == "thoracoscopic" and
                procedure_details["procedure_type"] == "pulmonary-lobectomy" and
                bert_confidence > 0.5):
                
                procedure = self._create_procedure_resource(
                    patient_id, relevant_text, procedure_details, timestamp, bert_confidence
                )
                
                entries.append({
                    "resource": procedure,
                    "request": {
                        "method": "POST",
                        "url": "Procedure"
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
            "text": "患者计划于2023年10月20日进行择期胸腔镜肺切除术，已签署知情同意书。",
            "timestamp": "2023-10-15T08:30:00Z",
            "topic": "手术计划"
        },
        {
            "text": "患者有吸烟史，每天吸烟约10支，但愿意在手术前戒烟。",
            "timestamp": "2023-10-15T09:00:00Z",
            "topic": "个人史"
        },
        {
            "text": "患者拟行择期胸腔镜肺叶切除术，术前检查已完成。",
            "timestamp": "2023-10-16T10:00:00Z",
            "topic": "术前准备"
        },
        {
            "text": "患者否认手术史，无特殊疾病史。",
            "timestamp": "2023-10-16T11:00:00Z",
            "topic": "既往史"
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
        print(f"  状态: {resource.get('status', 'N/A')}")
        
        if 'code' in resource:
            coding = resource['code'].get('coding', [{}])[0]
            print(f"  手术编码: {coding.get('code', 'N/A')} - {coding.get('display', 'N/A')}")
        
        if 'extension' in resource:
            print(f"  扩展数量: {len(resource['extension'])}")
            for ext in resource['extension']:
                url = ext.get('url', '')
                if 'priority' in url:
                    value = ext.get('valueCodeableConcept', {}).get('coding', [{}])[0]
                    print(f"    优先级: {value.get('display', 'N/A')}")
                elif 'approach' in url:
                    value = ext.get('valueCodeableConcept', {}).get('coding', [{}])[0]
                    print(f"    入路: {value.get('display', 'N/A')}")
    
    print("\n测试完成！")
