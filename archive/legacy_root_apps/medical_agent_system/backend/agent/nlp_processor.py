"""
医学NLP处理器 - 解析自然语言临床筛选条件
"""

import re
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import json

@dataclass
class ParsedQuery:
    """解析后的查询结果"""
    type: str  # 查询类型：age, smoking, blood_pressure, etc.
    condition: Dict[str, Any]  # 具体条件
    confidence: float  # 解析置信度
    original_query: str  # 原始查询

class NLPProcessor:
    """自然语言处理处理器"""
    
    def __init__(self):
        # 定义查询类型模式
        self.query_patterns = {
            "age": {
                "patterns": [
                    r'年龄\s*[<＜]\s*(\d+)\s*岁',
                    r'年龄\s*小于\s*(\d+)\s*岁',
                    r'年龄\s*低于\s*(\d+)\s*岁',
                    r'年龄\s*[>＞]\s*(\d+)\s*岁',
                    r'年龄\s*大于\s*(\d+)\s*岁',
                    r'年龄\s*高于\s*(\d+)\s*岁',
                    r'年龄\s*(\d+)\s*[至\-~～]\s*(\d+)\s*岁',
                    r'年龄范围\s*(\d+)\s*[至\-~～]\s*(\d+)'
                ],
                "keywords": ["年龄", "岁", "周岁", "年纪", "年岁"]
            },
            "smoking": {
                "patterns": [
                    r'每日吸烟\s*[>＞]\s*(\d+)\s*支',
                    r'每天吸烟\s*[>＞]\s*(\d+)\s*支',
                    r'吸烟\s*[>＞]\s*(\d+)\s*支/天',
                    r'抽烟\s*[>＞]\s*(\d+)\s*支',
                    r'吸烟量\s*[>＞]\s*(\d+)\s*支'
                ],
                "keywords": ["吸烟", "抽烟", "烟", "支", "香烟", "烟草"]
            },
            "blood_pressure": {
                "patterns": [
                    r'血压\s*[>＞]\s*(\d+)/(\d+)\s*mmHg',
                    r'血压\s*高于\s*(\d+)/(\d+)\s*mmHg',
                    r'BP\s*[>＞]\s*(\d+)/(\d+)',
                    r'收缩压\s*[>＞]\s*(\d+)\s*mmHg',
                    r'舒张压\s*[>＞]\s*(\d+)\s*mmHg'
                ],
                "keywords": ["血压", "BP", "收缩压", "舒张压", "mmHg"]
            },
            "bmi": {
                "patterns": [
                    r'BMI\s*[>＞]\s*(\d+(?:\.\d+)?)',
                    r'体重指数\s*[>＞]\s*(\d+(?:\.\d+)?)',
                    r'身体质量指数\s*[>＞]\s*(\d+(?:\.\d+)?)'
                ],
                "keywords": ["BMI", "体重指数", "身体质量指数"]
            },
            "gender": {
                "patterns": [
                    r'性别\s*[:：]\s*(男性|女[性])',
                    r'性别\s*为\s*(男性|女[性])',
                    r'(男性|女[性])\s*患者'
                ],
                "keywords": ["性别", "男性", "女性", "男", "女"]
            },
            "diagnosis": {
                "patterns": [
                    r'诊断\s*为\s*(.+)',
                    r'确诊\s*(.+)',
                    r'患有\s*(.+)',
                    r'诊断\s*[:：]\s*(.+)'
                ],
                "keywords": ["诊断", "确诊", "患有", "疾病", "病症"]
            }
        }
        
        # 定义条件提取函数
        self.condition_extractors = {
            "age": self._extract_age_condition,
            "smoking": self._extract_smoking_condition,
            "blood_pressure": self._extract_blood_pressure_condition,
            "bmi": self._extract_bmi_condition,
            "gender": self._extract_gender_condition,
            "diagnosis": self._extract_diagnosis_condition
        }
    
    def parse_clinical_query(self, query: str) -> Dict[str, Any]:
        """
        解析自然语言临床查询
        
        参数:
            query: 自然语言查询字符串
        
        返回:
            解析后的查询结果字典
        """
        query = query.strip()
        
        # 1. 检测查询类型
        query_type, confidence = self._detect_query_type(query)
        
        # 2. 提取具体条件
        condition = self._extract_condition(query_type, query)
        
        # 3. 构建结果
        result = {
            "type": query_type,
            "condition": condition,
            "confidence": confidence,
            "original_query": query,
            "normalized_query": self._normalize_query(query, query_type, condition)
        }
        
        return result
    
    def _detect_query_type(self, query: str) -> tuple[str, float]:
        """
        检测查询类型
        
        返回:
            (query_type, confidence)
        """
        scores = {}
        
        for query_type, config in self.query_patterns.items():
            score = 0.0
            
            # 关键词匹配得分
            keywords = config["keywords"]
            keyword_matches = sum(1 for keyword in keywords if keyword in query)
            keyword_score = min(keyword_matches * 0.3, 1.0)
            
            # 模式匹配得分
            patterns = config["patterns"]
            pattern_score = 0.0
            for pattern in patterns:
                if re.search(pattern, query, re.IGNORECASE):
                    pattern_score = 0.7  # 模式匹配权重更高
                    break
            
            # 综合得分
            score = keyword_score + pattern_score
            scores[query_type] = score
        
        # 找到最高得分的类型
        if not scores:
            return "unknown", 0.0
        
        best_type = max(scores, key=scores.get)
        confidence = scores[best_type]
        
        # 如果置信度太低，返回unknown
        if confidence < 0.3:
            return "unknown", confidence
        
        return best_type, confidence
    
    def _extract_condition(self, query_type: str, query: str) -> Dict[str, Any]:
        """
        根据查询类型提取具体条件
        
        参数:
            query_type: 查询类型
            query: 原始查询字符串
        
        返回:
            条件字典
        """
        if query_type in self.condition_extractors:
            return self.condition_extractors[query_type](query)
        else:
            return {"raw_query": query}
    
    def _extract_age_condition(self, query: str) -> Dict[str, Any]:
        """提取年龄条件"""
        condition = {"type": "age", "operator": None, "value": None, "range": None}
        
        # 检查小于条件
        less_patterns = [
            r'年龄\s*[<＜]\s*(\d+)\s*岁',
            r'年龄\s*小于\s*(\d+)\s*岁',
            r'年龄\s*低于\s*(\d+)\s*岁'
        ]
        
        for pattern in less_patterns:
            match = re.search(pattern, query)
            if match:
                condition["operator"] = "<"
                condition["value"] = int(match.group(1))
                return condition
        
        # 检查大于条件
        greater_patterns = [
            r'年龄\s*[>＞]\s*(\d+)\s*岁',
            r'年龄\s*大于\s*(\d+)\s*岁',
            r'年龄\s*高于\s*(\d+)\s*岁'
        ]
        
        for pattern in greater_patterns:
            match = re.search(pattern, query)
            if match:
                condition["operator"] = ">"
                condition["value"] = int(match.group(1))
                return condition
        
        # 检查范围条件
        range_patterns = [
            r'年龄\s*(\d+)\s*[至\-~～]\s*(\d+)\s*岁',
            r'年龄范围\s*(\d+)\s*[至\-~～]\s*(\d+)'
        ]
        
        for pattern in range_patterns:
            match = re.search(pattern, query)
            if match:
                condition["operator"] = "range"
                condition["range"] = {
                    "min": int(match.group(1)),
                    "max": int(match.group(2))
                }
                return condition
        
        # 默认返回原始查询
        condition["raw_query"] = query
        return condition
    
    def _extract_smoking_condition(self, query: str) -> Dict[str, Any]:
        """提取吸烟条件"""
        condition = {"type": "smoking", "operator": ">", "value": None}
        
        patterns = [
            r'每日吸烟\s*[>＞]\s*(\d+)\s*支',
            r'每天吸烟\s*[>＞]\s*(\d+)\s*支',
            r'吸烟\s*[>＞]\s*(\d+)\s*支/天',
            r'抽烟\s*[>＞]\s*(\d+)\s*支',
            r'吸烟量\s*[>＞]\s*(\d+)\s*支'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, query)
            if match:
                condition["value"] = int(match.group(1))
                return condition
        
        # 默认值
        condition["value"] = 5  # 默认>5支
        condition["raw_query"] = query
        return condition
    
    def _extract_blood_pressure_condition(self, query: str) -> Dict[str, Any]:
        """提取血压条件"""
        condition = {"type": "blood_pressure", "operator": ">", "systolic": None, "diastolic": None}
        
        patterns = [
            r'血压\s*[>＞]\s*(\d+)/(\d+)\s*mmHg',
            r'血压\s*高于\s*(\d+)/(\d+)\s*mmHg',
            r'BP\s*[>＞]\s*(\d+)/(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, query)
            if match:
                condition["systolic"] = int(match.group(1))
                condition["diastolic"] = int(match.group(2))
                return condition
        
        # 检查单独的收缩压或舒张压
        systolic_pattern = r'收缩压\s*[>＞]\s*(\d+)\s*mmHg'
        diastolic_pattern = r'舒张压\s*[>＞]\s*(\d+)\s*mmHg'
        
        systolic_match = re.search(systolic_pattern, query)
        diastolic_match = re.search(diastolic_pattern, query)
        
        if systolic_match:
            condition["systolic"] = int(systolic_match.group(1))
        
        if diastolic_match:
            condition["diastolic"] = int(diastolic_match.group(1))
        
        # 默认值
        if condition["systolic"] is None:
            condition["systolic"] = 140
        if condition["diastolic"] is None:
            condition["diastolic"] = 90
        
        condition["raw_query"] = query
        return condition
    
    def _extract_bmi_condition(self, query: str) -> Dict[str, Any]:
        """提取BMI条件"""
        condition = {"type": "bmi", "operator": ">", "value": None}
        
        patterns = [
            r'BMI\s*[>＞]\s*(\d+(?:\.\d+)?)',
            r'体重指数\s*[>＞]\s*(\d+(?:\.\d+)?)',
            r'身体质量指数\s*[>＞]\s*(\d+(?:\.\d+)?)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, query)
            if match:
                condition["value"] = float(match.group(1))
                return condition
        
        # 默认值
        condition["value"] = 30.0
        condition["raw_query"] = query
        return condition
    
    def _extract_gender_condition(self, query: str) -> Dict[str, Any]:
        """提取性别条件"""
        condition = {"type": "gender", "value": None}
        
        patterns = [
            r'性别\s*[:：]\s*(男性|女[性])',
            r'性别\s*为\s*(男性|女[性])',
            r'(男性|女[性])\s*患者'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, query)
            if match:
                gender = match.group(1)
                if "男" in gender:
                    condition["value"] = "male"
                elif "女" in gender:
                    condition["value"] = "female"
                return condition
        
        condition["raw_query"] = query
        return condition
    
    def _extract_diagnosis_condition(self, query: str) -> Dict[str, Any]:
        """提取诊断条件"""
        condition = {"type": "diagnosis", "value": None}
        
        patterns = [
            r'诊断\s*为\s*(.+)',
            r'确诊\s*(.+)',
            r'患有\s*(.+)',
            r'诊断\s*[:：]\s*(.+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, query)
            if match:
                condition["value"] = match.group(1).strip()
                return condition
        
        condition["raw_query"] = query
        return condition
    
    def _normalize_query(self, query: str, query_type: str, condition: Dict[str, Any]) -> str:
        """标准化查询字符串"""
        if query_type == "age":
            if condition.get("operator") == "<":
                return f"年龄＜{condition['value']}岁"
            elif condition.get("operator") == ">":
                return f"年龄＞{condition['value']}岁"
            elif condition.get("range"):
                return f"年龄{condition['range']['min']}-{condition['range']['max']}岁"
        
        elif query_type == "smoking":
            return f"每日吸烟＞{condition.get('value', 5)}支"
        
        elif query_type == "blood_pressure":
            systolic = condition.get('systolic', 140)
            diastolic = condition.get('diastolic', 90)
            return f"血压＞{systolic}/{diastolic}mmHg"
        
        elif query_type == "bmi":
            return f"BMI＞{condition.get('value', 30)}"
        
        elif query_type == "gender":
            gender = condition.get('value', '')
            if gender == 'male':
                return "性别：男性"
            elif gender == 'female':
                return "性别：女性"
        
        elif query_type == "diagnosis":
            return f"诊断：{condition.get('value', '')}"
        
        return query
    
    def validate_query(self, query: str) -> Dict[str, Any]:
        """
        验证查询是否有效
        
        参数:
            query: 查询字符串
        
        返回:
            验证结果
        """
        parsed = self.parse_clinical_query(query)
        
        is_valid = parsed["confidence"] >= 0.3
        suggestions = []
        
        if not is_valid:
            # 提供建议
            if "年龄" in query or "岁" in query:
                suggestions.append("请使用格式：'年龄＜75岁' 或 '年龄18-80岁'")
            elif "吸烟" in query or "烟" in query:
                suggestions.append("请使用格式：'每日吸烟＞5支'")
            elif "血压" in query:
                suggestions.append("请使用格式：'血压＞140/90mmHg'")
            elif "BMI" in query:
                suggestions.append("请使用格式：'BMI＞30'")
            elif "性别" in query:
                suggestions.append("请使用格式：'性别：男性' 或 '性别：女性'")
            else:
                suggestions.append("请明确描述筛选条件，如：'年龄＜75岁', '每日吸烟＞5支', '血压＞140/90mmHg'")
        
        return {
            "is_valid": is_valid,
            "parsed_query": parsed,
            "suggestions": suggestions,
            "confidence": parsed["confidence"]
        }
    
    def get_query_examples(self, query_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        获取查询示例
        
        参数:
            query_type: 查询类型（可选）
        
        返回:
            示例列表
        """
        examples = [
            {
                "type": "age",
                "examples": [
                    "年龄＜75岁",
                    "年龄＞18岁",
                    "年龄18-80岁",
                    "年龄范围：18-80岁"
                ],
                "description": "年龄筛选条件"
            },
            {
                "type": "smoking",
                "examples": [
                    "每日吸烟＞5支",
                    "每天吸烟＞10支",
                    "吸烟量＞20支/天"
                ],
                "description": "吸烟状态筛选条件"
            },
            {
                "type": "blood_pressure",
                "examples": [
                    "血压＞140/90mmHg",
                    "收缩压＞140mmHg",
                    "舒张压＞90mmHg"
               