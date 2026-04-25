# -*- coding: utf-8 -*-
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
        """
        初始化FHIR资源生成器
        
        Args:
            fhir_api_base: FHIR API基础URL
        """
        self.fhir_api_base = fhir_api_base
        
        # 初始化BERT tokenizer（使用中文BERT预训练模型）
        self.tokenizer = BertTokenizer.from_pretrained('bert-base-chinese')
        
        # 年龄相关关键词（用于规则匹配）
        self.age_keywords = ["年龄", "岁", "周岁", "年纪", "年岁", "年", "出生", "生日", "出生日期", "出生年月"]
        self.number_keywords = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十", 
                               "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
                               "三十", "四十", "五十", "六十", "七十", "八十", "九十", "百"]
        
        # 年龄提取模式
        self.age_patterns = [
            r'年龄\s*(\d+)\s*岁',
            r'年龄\s*(\d+)\s*周岁',
            r'(\d+)\s*岁',
            r'(\d+)\s*周岁',
            r'年龄[:：]\s*(\d+)',
            r'年龄\s*约?\s*(\d+)\s*岁',
            r'年龄\s*(\d+)\s*余岁',
            r'(\d+)\s*岁[，。,.]',
            r'年龄\s*(\d+)\s*',
            r'患者\s*(\d+)\s*岁',
            r'病人\s*(\d+)\s*岁',
            r'(\d+)\s*岁患者',
            r'(\d+)\s*岁病人'
        ]
        
        # 年龄范围模式（用于提取年龄范围）
        self.age_range_patterns = [
            r'年龄\s*(\d+)\s*[至\-~～]\s*(\d+)\s*岁',
            r'年龄\s*(\d+)\s*[至\-~～]\s*(\d+)\s*周岁',
            r'(\d+)\s*[至\-~～]\s*(\d+)\s*岁',
            r'(\d+)\s*[至\-~～]\s*(\d+)\s*周岁',
            r'年龄范围\s*(\d+)\s*[至\-~～]\s*(\d+)'
        ]
        
        # 出生日期提取模式
        self.birthdate_patterns = [
            r'出生[于]?\s*(\d{4})年(\d{1,2})月(\d{1,2})日',
            r'出生[于]?\s*(\d{4})-(\d{1,2})-(\d{1,2})',
            r'出生[于]?\s*(\d{4})/(\d{1,2})/(\d{1,2})',
            r'出生日期[:：]\s*(\d{4})年(\d{1,2})月(\d{1,2})日',
            r'生日[:：]\s*(\d{4})年(\d{1,2})月(\d{1,2})日'
        ]
        
        # 年龄比较关键词
        self.comparison_keywords = {
            "小于": ["<", "＜", "小于", "低于", "不足", "不满", "未满", "不到"],
            "大于": [">", "＞", "大于", "高于", "超过", "超出", "多于", "不止"]
        }
    
    def _bert_text_classification(self, text: str) -> Dict[str, float]:
        """
        使用BERT进行文本分类，判断文本是否包含年龄相关信息
        
        Args:
            text: 输入文本
            
        Returns:
            分类概率字典
        """
        # 使用BERT tokenizer进行特征提取
        tokens = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
        
        # 使用规则+BERT特征的综合方法
        # 1. 检查是否包含年龄关键词
        has_age_keyword = any(keyword in text for keyword in self.age_keywords)
        
        # 2. 使用BERT tokenizer进行分词，检查是否有相关token
        tokenized = self.tokenizer.tokenize(text)
        age_tokens = set(self.tokenizer.tokenize(" ".join(self.age_keywords)))
        
        # 计算年龄相关token的比例
        age_token_count = sum(1 for token in tokenized if token in age_tokens)
        age_token_ratio = age_token_count / max(len(tokenized), 1)
        
        # 3. 检查是否包含数字（年龄通常包含数字）
        has_numbers = any(char.isdigit() for char in text)
        
        # 4. 结合规则和BERT特征
        age_probability = 0.0
        if has_age_keyword:
            age_probability = 0.6 + 0.2 * age_token_ratio + 0.2 * float(has_numbers)
        else:
            age_probability = 0.3 * age_token_ratio + 0.2 * float(has_numbers)
        
        return {
            "age_related": min(age_probability, 1.0),  # 确保不超过1.0
            "has_age_keyword": float(has_age_keyword),
            "age_token_ratio": age_token_ratio,
            "has_numbers": float(has_numbers)
        }
    
    def _extract_relevant_sentence(self, text: str) -> str:
        """
        使用BERT tokenizer辅助提取最相关的句子（包含年龄信息）
        
        Args:
            text: 原始文本
            
        Returns:
             最相关的句子
        """
        # 分割文本为句子
        sentences = re.split(r'[。！？；\n]', text)
        
        # 为每个句子计算年龄相关度得分
        sentence_scores = []
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 3:  # 跳过太短的句子
                continue
                
            # 计算得分：关键词匹配 + BERT token相似度 + 数字存在
            score = 0.0
            
            # 1. 关键词匹配得分
            keyword_score = sum(1 for keyword in self.age_keywords if keyword in sentence)
            
            # 2. BERT token相似度
            tokenized_sentence = set(self.tokenizer.tokenize(sentence))
            age_tokens = set(self.tokenizer.tokenize(" ".join(self.age_keywords)))
            token_overlap = len(tokenized_sentence.intersection(age_tokens))
            
            # 3. 数字存在得分
            has_digit = any(char.isdigit() for char in sentence)
            digit_score = 1.0 if has_digit else 0.0
            
            # 4. 年龄模式匹配得分
            pattern_match_score = 0.0
            for pattern in self.age_patterns:
                if re.search(pattern, sentence):
                    pattern_match_score = 2.0  # 模式匹配权重更高
                    break
            
            score = keyword_score * 0.5 + token_overlap * 0.2 + digit_score * 0.3 + pattern_match_score
            
            sentence_scores.append((sentence, score))
        
        # 返回得分最高的句子
        if sentence_scores:
            best_sentence = max(sentence_scores, key=lambda x: x[1])
            # 如果最高得分太低，返回原始文本片段
            if best_sentence[1] < 0.5:
                return text[:100] + "..." if len(text) > 100 else text
            return best_sentence[0]
        else:
            return text[:100] + "..." if len(text) > 100 else text
    
    def _extract_age_from_text(self, text: str) -> Optional[int]:
        """
        使用规则匹配从文本中提取年龄
        
        Args:
            text: 文本内容
            
        Returns:
            提取的年龄，如果未找到则返回None
        """
        # 首先使用BERT tokenizer进行预处理，增强数字识别
        tokens = self.tokenizer.tokenize(text)
        token_text = " ".join(tokens)
        
        # 在原始文本中搜索年龄模式
        for pattern in self.age_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    age = int(match.group(1))
                    # 验证年龄合理性（0-150岁）
                    if 0 <= age <= 150:
                        return age
                except (ValueError, IndexError):
                    continue
        
        # 在tokenized文本中搜索
        for pattern in self.age_patterns:
            token_match = re.search(pattern, token_text)
            if token_match:
                try:
                    age = int(token_match.group(1))
                    if 0 <= age <= 150:
                        return age
                except (ValueError, IndexError):
                    continue
        
        # 尝试提取出生日期并计算年龄
        birth_date = self._extract_birthdate(text)
        if birth_date:
            age = self._calculate_age_from_birthdate(birth_date)
            if age is not None:
                return age
        
        return None
    
    def _extract_birthdate(self, text: str) -> Optional[str]:
        """
        从文本中提取出生日期
        
        Args:
            text: 文本内容
            
        Returns:
            ISO格式的出生日期字符串，如果未找到则返回None
        """
        for pattern in self.birthdate_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    year = int(match.group(1))
                    month = int(match.group(2))
                    day = int(match.group(3))
                    
                    # 验证日期合理性
                    if 1900 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31:
                        return f"{year:04d}-{month:02d}-{day:02d}"
                except (ValueError, IndexError):
                    continue
        
        return None
    
    def _calculate_age_from_birthdate(self, birthdate_str: str) -> Optional[int]:
        """
        根据出生日期计算年龄
        
        Args:
            birthdate_str: ISO格式的出生日期字符串
            
        Returns:
            计算出的年龄，如果无法计算则返回None
        """
        try:
            birthdate = datetime.strptime(birthdate_str, "%Y-%m-%d")
            today = datetime.now()
            
            age = today.year - birthdate.year
            
            # 调整生日还未到的情况
            if (today.month, today.day) < (birthdate.month, birthdate.day):
                age -= 1
            
            return age if age >= 0 else None
        except (ValueError, TypeError):
            return None
    
    def _check_age_condition(self, age: int) -> Dict[str, Any]:
        """
        检查年龄是否符合筛选条件（年龄＜75岁）
        
        Args:
            age: 年龄
            
        Returns:
            包含条件检查结果的字典
        """
        meets_criterion = age < 75
        
        return {
            "age": age,
            "meets_criterion": meets_criterion,
            "criterion_text": "年龄＜75岁",
            "condition_met": meets_criterion,
            "reason": f"年龄{age}岁{'小于' if meets_criterion else '不小于'}75岁"
        }
    
    def _analyze_age_context(self, text: str) -> Dict[str, Any]:
        """
        综合分析年龄上下文
        
        Args:
            text: 文本内容
            
        Returns:
            年龄上下文分析结果
        """
        # 使用BERT进行文本分类
        bert_result = self._bert_text_classification(text)
        
        # 提取年龄信息
        extracted_age = self._extract_age_from_text(text)
        relevant_sentence = self._extract_relevant_sentence(text)
        
        # 检查年龄条件
        age_check_result = None
        if extracted_age is not None:
            age_check_result = self._check_age_condition(extracted_age)
        
        # 检查是否包含年龄比较关键词
        has_comparison = False
        comparison_type = None
        for comp_type, keywords in self.comparison_keywords.items():
            if any(keyword in text for keyword in keywords):
                has_comparison = True
                comparison_type = comp_type
                break
        
        return {
            "bert_classification": bert_result,
            "extracted_age": extracted_age,
            "relevant_sentence": relevant_sentence,
            "age_check_result": age_check_result,
            "has_comparison": has_comparison,
            "comparison_type": comparison_type,
            "text_snippet": text[:150] + "..." if len(text) > 150 else text
        }
    
    def _create_research_subject_resource(self, patient_id: str, text: str, timestamp: str, 
                                         analysis_result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        创建ResearchSubject资源
        
        Args:
            patient_id: 患者ID
            text: 原始文本
            timestamp: 时间戳
            analysis_result: 分析结果
            
        Returns:
            ResearchSubject资源字典，如果无效则返回None
        """
        # 检查是否有年龄信息
        if analysis_result["extracted_age"] is None:
            return None
        
        # 检查是否符合筛选条件
        if not analysis_result["age_check_result"]["meets_criterion"]:
            # 虽然不符合条件，但仍然创建资源，但标记为不符合
            pass
        
        resource_id = str(uuid.uuid1())
        
        # 构建年龄扩展
        age_extension = {
            "url": "http://localhost:3456/api/terminology/Extension/cnwqk925-age-extension",
            "valueInteger": analysis_result["extracted_age"]
        }
        
        # 构建条件符合性扩展
        criterion_extension = {
            "url": "http://localhost:3456/api/terminology/Extension/cnwqk925-age-criterion",
            "valueBoolean": analysis_result["age_check_result"]["meets_criterion"]
        }
        
        # 构建BERT置信度扩展
        bert_confidence_extension = {
            "url": "http://localhost:3456/api/terminology/Extension/cnwqk925-bert-confidence",
            "valueDecimal": float(analysis_result["bert_classification"]["age_related"])
        }
        
        # 构建ResearchSubject资源
        research_subject = {
            "resourceType": "ResearchSubject",
            "id": resource_id,
            "meta": {
                "profile": [
                    "http://localhost:3456/api/terminology/Profile/cnwqk925-ResearchSubject"
                ]
            },
            "text": {
                "status": "generated",
                "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\">"
                       f"<h3>年龄筛选分析结果</h3>"
                       f"<p><strong>相关文本：</strong>{analysis_result['relevant_sentence']}</p>"
                       f"<p><strong>提取年龄：</strong>{analysis_result['extracted_age']}岁</p>"
                       f"<p><strong>筛选条件：</strong>{analysis_result['age_check_result']['criterion_text']}</p>"
                       f"<p><strong>是否符合：</strong>{'是' if analysis_result['age_check_result']['meets_criterion'] else '否'} ({analysis_result['age_check_result']['reason']})</p>"
                       f"<p><strong>BERT置信度：</strong>{analysis_result['bert_classification']['age_related']:.2f}</p>"
                       f"</div>"
            },
            "extension": [age_extension, criterion_extension, bert_confidence_extension],
            "status": "candidate",
            "study": {
                "reference": "ResearchStudy/age-screening-study"
            },
            "individual": {
                "reference": f"Patient/{patient_id}"
            },
            "period": {
                "start": timestamp
            }
        }
        
        return research_subject
    
    def parse_clinical_text_to_fhir_bundle(self, patient_id: str, case_reports: List[Dict[str, str]], 
                                         ai_algorithm_type: str = "nlp") -> Dict[str, Any]:
        """
        从临床文本中解析年龄信息并构建FHIR Bundle
        
        Args:
            patient_id: 患者资源ID
            case_reports: 临床报告列表，每个报告包含timestamp、topic和text字段
            ai_algorithm_type: 算法类型，默认为nlp
            
        Returns:
            FHIR Bundle资源包，包含生成的ResearchSubject资源
        """
        entries = []
        
        for report in case_reports:
            text = report.get("text", "")
            timestamp = report.get("timestamp", datetime.now().isoformat())
            topic = report.get("topic", "")
            
            # 只处理可能包含年龄信息的主题
            relevant_topics = {"主诉", "现病史", "既往史", "个人史", "一般情况", "基本信息"}
            if topic not in relevant_topics:
                continue
            
            # 分析年龄上下文
            analysis_result = self._analyze_age_context(text)
            
            # 创建ResearchSubject资源
            research_subject = self._create_research_subject_resource(patient_id, text, timestamp, analysis_result)
            
            if research_subject:
                entries.append({
                    "resource": research_subject,
                    "request": {
                        "method": "POST",
                        "url": "ResearchSubject"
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
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu3"
    generator = FHIRResourceBundleGenerator(fhir_api_base)
    
    # 测试用例
    test_case_reports = [
        {
            "text": "患者男性，65岁，因反复咳嗽、咳痰10年，加重伴气促1周入院。患者有吸烟史40年，每天20支。",
            "timestamp": "2023-10-15T08:30:00Z",
            "topic": "主诉"
        },
        {
            "text": "患者基本信息：年龄68岁，性别男，身高175cm，体重70kg。出生日期：1955年3月15日。",
            "timestamp": "2023-10-15T09:00:00Z",
            "topic": "基本信息"
        },
        {
            "text": "现病史：患者10年前无明显诱因出现咳嗽、咳痰，每年冬季加重。5年前诊断为慢性阻塞性肺疾病。",
            "timestamp": "2023-10-15T10:00:00Z",
            "topic": "现病史"
        },
        {
            "text": "患者年龄80岁，有高血压病史20年，糖尿病史15年。",
            "timestamp": "2023-10-15T11:00:00Z",
            "topic": "既往史"
        },
        {
            "text": "患者年龄45岁，因体检发现肺部结节就诊。",
            "timestamp": "2023-10-15T12:00:00Z",
            "topic": "主诉"
        },
        {
            "text": "个人史：患者不吸烟，不饮酒。职业为教师。",
            "timestamp": "2023-10-15T13:00:00Z",
            "topic": "个人史"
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
        
        # 打印扩展信息
        if 'extension' in resource:
            for ext in resource['extension']:
                url = ext.get('url', '')
                if 'age-extension' in url:
                    age = ext.get('valueInteger', '未知')
                    print(f"  提取年龄: {age}岁")
                elif 'age-criterion' in url:
                    meets = ext.get('valueBoolean', False)
                    print(f"  是否符合筛选条件(年龄＜75岁): {'是' if meets else '否'}")
                elif 'bert-confidence' in url:
                    confidence = ext.get('valueDecimal', 0.0)
                    print(f"  BERT置信度: {confidence:.2f}")
        
        # 打印文本摘要
        if 'text' in resource and 'div' in resource['text']:
            # 提取纯文本内容（简化显示）
            div_text = resource['text']['div']
            # 移除HTML标签进行简化显示
            clean_text = re.sub(r'<[^>]+>', ' ', div_text)
            clean_text = re.sub(r'\s+', ' ', clean_text).strip()
            print(f"  分析摘要: {clean_text[:100]}...")
    
    print("\n测试完成！")
