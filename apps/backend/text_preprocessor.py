# -*- coding: utf-8 -*-
"""
文本预处理模块
功能：
1. 自动分句 - 按句子/段落切分非结构化临床文本
2. Topic自动分类 - 根据关键词判断文本所属主题
3. 转换为case_reports格式
"""

import re
from datetime import datetime
from typing import List, Dict, Any, Optional


class TextPreprocessor:
    """临床文本预处理"""
    
    def __init__(self):
        # Topic分类关键词映射
        self.topic_keywords = {
            "主诉": [
                "主诉", "因.*就诊", "因.*入院", "因.*体检",
                "发现", "出现", "表现为", "主要表现为"
            ],
            "现病史": [
                "现病史", "患者.*出现", "患者.*伴", "患者.*无",
                "病程", "以来", "症状", "情况"
            ],
            "既往史": [
                "既往史", "曾患", "有.*病史", "有.*病", "曾行",
                "否认", "高血压病史", "糖尿病病史", "冠心病病史"
            ],
            "个人史": [
                "个人史", "吸烟", "饮酒", "饮酒史", "抽烟",
                "婚育史", "已婚", "嗜", "习惯"
            ],
            "家族史": [
                "家族史", "父亲", "母亲", "家族中", "遗传"
            ],
            "诊断": [
                "诊断", "确诊", "考虑", "为", "符合",
                "疾病", "病变", "肿瘤", "癌", "炎症"
            ],
            "手术史": [
                "手术史", "手术", "切除", "术", "腹腔镜",
                "开腹", "介入", "放疗", "化疗"
            ],
            "治疗": [
                "治疗", "给予", "使用", "服用", "口服",
                "静滴", "输液", "对症", "方案"
            ],
            "体检": [
                "体检", "检查", "B超", "CT", "MRI",
                "X线", "化验", "实验室"
            ],
            "一般项目": [
                "患者", "男性", "女性", "岁", "年龄",
                "姓名", "住院", "门诊"
            ]
        }
        
        # 编译正则表达式
        self.topic_patterns = {}
        for topic, keywords in self.topic_keywords.items():
            patterns = [re.compile(k) for k in keywords]
            self.topic_patterns[topic] = patterns
    
    def split_sentences(self, text: str) -> List[str]:
        """
        将文本分割成句子
        """
        if not text:
            return []
        
        normalized_text = text.replace("\r\n", "\n").replace("\r", "\n")
        # 先按换行分段，再按中文句号/问号/分号继续切分
        lines = normalized_text.split('\n')
        sentences = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 去除【】等标记
            line = re.sub(r'【|】', '', line)
            line = line.strip()
            
            if not line:
                continue
            
            parts = re.split(r'(?<=[。！？；;])\s*', line)
            for part in parts:
                part = part.strip()
                if not part:
                    continue

                # 如果片段太短（可能是标题），尝试并入上一句
                if len(part) < 4:
                    if sentences:
                        sentences[-1] += " " + part
                    continue

                sentences.append(part)
        
        return sentences
    
    def classify_topic(self, sentence: str) -> str:
        """
        根据关键词自动判断文本所属的topic
        """
        sentence = sentence.strip()
        if not sentence:
            return "其他"
        
        # 优先级判断
        topic_priority = [
            "诊断", "手术史", "治疗", "主诉", "现病史",
            "既往史", "个人史", "家族史", "体检", "一般项目"
        ]
        
        best_topic = "其他"
        best_score = 0
        
        for topic in topic_priority:
            patterns = self.topic_patterns.get(topic, [])
            score = 0
            for pattern in patterns:
                if pattern.search(sentence):
                    score += 1
            
            if score > best_score:
                best_score = score
                best_topic = topic
        
        # 如果没有任何匹配，返回"其他"
        if best_score == 0:
            return "其他"
        
        return best_topic
    
    def preprocess(self, text: str, patient_id: str = "unknown") -> List[Dict[str, str]]:
        """
        预处理非结构化临床文本，转换为case_reports格式
        
        Args:
            text: 非结构化临床文本
            patient_id: 患者ID
            
        Returns:
            case_reports格式的列表
        """
        if not text:
            return []
        
        sentences = self.split_sentences(text)
        
        case_reports = []
        timestamp = datetime.now().isoformat() + "Z"
        
        for i, sentence in enumerate(sentences):
            topic = self.classify_topic(sentence)
            
            case_reports.append({
                "patient_id": patient_id,
                "topic": topic,
                "text": sentence,
                "timestamp": timestamp,
                "original_index": i
            })
        
        return case_reports
    
    def preprocess_with_sections(self, text: str, patient_id: str = "unknown") -> Dict[str, List[Dict[str, str]]]:
        """
        预处理并按section组织结果
        
        Returns:
            {
                "sections": {
                    "主诉": [...],
                    "既往史": [...],
                    ...
                },
                "case_reports": [...]
            }
        """
        case_reports = self.preprocess(text, patient_id)
        
        sections = {}
        for report in case_reports:
            topic = report["topic"]
            if topic not in sections:
                sections[topic] = []
            sections[topic].append(report)
        
        return {
            "sections": sections,
            "case_reports": case_reports
        }


# 测试代码
if __name__ == "__main__":
    preprocessor = TextPreprocessor()
    
    # 测试文本
    test_text = """
患者男性，68岁，因呕血3小时急诊入院。

【现病史】
患者3小时前无明显诱因出现呕血，量约500ml，色鲜红，伴头晕乏力。

【既往史】
患者有高血压病史10年，规律服用降压药。否认糖尿病病史。

【个人史】
患者吸烟30年，每日吸烟20支。偶尔饮酒。

【诊断】
肝硬化合并食管胃底静脉曲张破裂出血。

【手术史】
患者5年前因胆囊结石行腹腔镜胆囊切除术。
"""
    
    print("=" * 60)
    print("文本预处理测试")
    print("=" * 60)
    
    # 测试分句
    sentences = preprocessor.split_sentences(test_text)
    print(f"\n分句结果 ({len(sentences)} 句):")
    for i, s in enumerate(sentences):
        print(f"  {i+1}. {s[:40]}...")
    
    # 测试Topic分类
    print("\nTopic分类结果:")
    for s in sentences[:5]:
        topic = preprocessor.classify_topic(s)
        print(f"  [{topic}] {s[:30]}...")
    
    # 测试完整预处理
    print("\n完整预处理结果:")
    result = preprocessor.preprocess_with_sections(test_text, "P001")
    
    for topic, reports in result["sections"].items():
        print(f"\n【{topic}】({len(reports)}条)")
        for r in reports[:2]:
            print(f"  - {r['text'][:40]}...")
