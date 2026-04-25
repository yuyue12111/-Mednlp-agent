#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单的医学NLP代码自动生成Agent后端服务
用于测试前端连接
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import sys
import json
import uuid
from datetime import datetime

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# 存储生成的代码（简单内存存储）
generated_codes = {}

class SimpleCodeGenerator:
    """简单的代码生成器"""
    
    def generate_nlp_code(self, clinical_query: str, problem_type: str = "age", emr_data: list = None):
        """生成简单的NLP代码"""
        
        # 根据问题类型生成不同的代码
        if problem_type == "age":
            code = '''# 年龄筛选代码
import re

def extract_age_from_text(text):
    """从文本中提取年龄信息"""
    # 匹配年龄模式：数字+岁
    age_pattern = r'(\\d+)[岁]'
    matches = re.findall(age_pattern, text)
    
    if matches:
        # 返回找到的第一个年龄
        return int(matches[0])
    return None

def filter_patients_by_age(emr_data, max_age=75):
    """筛选年龄小于指定值的患者"""
    results = []
    
    for record in emr_data:
        text = record.get("text", "")
        age = extract_age_from_text(text)
        
        if age is not None and age < max_age:
            results.append({
                "text": text,
                "age": age,
                "timestamp": record.get("timestamp"),
                "topic": record.get("topic")
            })
    
    return results

# 使用示例
if __name__ == "__main__":
    # 测试数据
    test_data = [
        {"text": "患者男性，65岁，因反复咳嗽、咳痰10年入院。", "timestamp": "2023-10-15T08:30:00Z", "topic": "主诉"},
        {"text": "患者基本信息：年龄68岁，性别男。", "timestamp": "2023-10-15T09:00:00Z", "topic": "基本信息"},
        {"text": "患者80岁，有高血压病史。", "timestamp": "2023-10-15T10:00:00Z", "topic": "既往史"}
    ]
    
    # 筛选年龄小于75岁的患者
    filtered = filter_patients_by_age(test_data, max_age=75)
    print(f"找到 {len(filtered)} 名符合条件的患者")
    for patient in filtered:
        print(f"- {patient['text']} (年龄: {patient['age']}岁)")'''
            
        elif problem_type == "smoking":
            code = '''# 吸烟状态筛选代码
import re

def extract_smoking_info(text):
    """从文本中提取吸烟信息"""
    # 吸烟关键词
    smoking_keywords = ["吸烟", "抽烟", "烟", "香烟", "烟草"]
    cessation_keywords = ["戒烟", "停止吸烟", "不吸烟", "禁烟"]
    
    # 检查是否包含吸烟相关词汇
    has_smoking = any(keyword in text for keyword in smoking_keywords)
    has_cessation = any(keyword in text for keyword in cessation_keywords)
    
    # 提取吸烟量
    quantity_pattern = r'(\\d+)[支根]'
    quantities = re.findall(quantity_pattern, text)
    quantity = int(quantities[0]) if quantities else 0
    
    return {
        "has_smoking": has_smoking,
        "has_cessation": has_cessation,
        "quantity": quantity
    }

def filter_smokers(emr_data, min_quantity=5):
    """筛选吸烟量大于指定值的患者"""
    results = []
    
    for record in emr_data:
        text = record.get("text", "")
        info = extract_smoking_info(text)
        
        # 筛选条件：有吸烟信息且吸烟量大于最小值
        if info["has_smoking"] and not info["has_cessation"] and info["quantity"] > min_quantity:
            results.append({
                "text": text,
                "smoking_quantity": info["quantity"],
                "timestamp": record.get("timestamp"),
                "topic": record.get("topic")
            })
    
    return results

# 使用示例
if __name__ == "__main__":
    # 测试数据
    test_data = [
        {"text": "患者吸烟20支/天，已有10年吸烟史。", "timestamp": "2023-10-15T08:30:00Z", "topic": "生活习惯"},
        {"text": "患者自述每日吸烟15支。", "timestamp": "2023-10-15T09:00:00Z", "topic": "个人史"},
        {"text": "患者不吸烟。", "timestamp": "2023-10-15T10:00:00Z", "topic": "吸烟史"}
    ]
    
    # 筛选每日吸烟大于5支的患者
    filtered = filter_smokers(test_data, min_quantity=5)
    print(f"找到 {len(filtered)} 名符合条件的患者")
    for patient in filtered:
        print(f"- {patient['text']} (吸烟量: {patient['smoking_quantity']}支/天)")'''
            
        else:  # surgery
            code = '''# 手术筛选代码
import re

def extract_surgery_info(text):
    """从文本中提取手术信息"""
    # 手术关键词
    surgery_keywords = ["手术", "切除术", "治疗", "操作", "术", "外科", "开刀"]
    anus_keywords = ["肛门", "肛", "痔", "瘘", "肛瘘", "痔疮", "肛周", "直肠"]
    
    # 检查是否包含手术相关词汇
    has_surgery = any(keyword in text for keyword in surgery_keywords)
    has_anus = any(keyword in text for keyword in anus_keywords)
    
    return {
        "has_surgery": has_surgery,
        "has_anus_surgery": has_surgery and has_anus
    }

def filter_anus_surgery_patients(emr_data):
    """筛选接受肛门手术的患者"""
    results = []
    
    for record in emr_data:
        text = record.get("text", "")
        info = extract_surgery_info(text)
        
        # 筛选条件：有肛门手术信息
        if info["has_anus_surgery"]:
            results.append({
                "text": text,
                "timestamp": record.get("timestamp"),
                "topic": record.get("topic")
            })
    
    return results

# 使用示例
if __name__ == "__main__":
    # 测试数据
    test_data = [
        {"text": "患者因痔疮行手术治疗。", "timestamp": "2023-10-15T08:30:00Z", "topic": "手术史"},
        {"text": "患者接受肛门瘘管切除术。", "timestamp": "2023-10-15T09:00:00Z", "topic": "治疗记录"},
        {"text": "患者有高血压病史。", "timestamp": "2023-10-15T10:00:00Z", "topic": "既往史"}
    ]
    
    # 筛选肛门手术患者
    filtered = filter_anus_surgery_patients(test_data)
    print(f"找到 {len(filtered)} 名符合条件的患者")
    for patient in filtered:
        print(f"- {patient['text']}")'''
        
        return {
            "code": code,
            "metadata": {
                "problem_type": problem_type,
                "clinical_query": clinical_query,
                "generated_at": datetime.now().isoformat(),
                "code_lines": len(code.split('\n'))
            }
        }

# 初始化代码生成器
code_generator = SimpleCodeGenerator()

@app.route('/')
def index():
    """首页"""
    return jsonify({
        "status": "running",
        "service": "医学NLP代码自动生成Agent后端（简化版）",
        "version": "1.0.0",
        "endpoints": {
            "/api/health": "健康检查",
            "/api/generate-code": "生成NLP代码",
            "/api/execute-code": "执行代码",
            "/api/test-examples": "获取测试示例"
        }
    })

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查接口"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "medical-nlp-agent-backend-simple"
    })

@app.route('/api/generate-code', methods=['POST'])
def generate_code():
    """
    生成NLP代码接口
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "请求体不能为空"}), 400
        
        clinical_query = data.get('clinical_query', '').strip()
        problem_type = data.get('problem_type', 'age')
        emr_data = data.get('emr_data', [])
        
        if not clinical_query:
            return jsonify({"error": "临床查询条件不能为空"}), 400
        
        # 生成代码
        result = code_generator.generate_nlp_code(
            clinical_query=clinical_query,
            problem_type=problem_type,
            emr_data=emr_data
        )
        
        # 生成唯一ID
        code_id = str(uuid.uuid4())
        generated_codes[code_id] = {
            "code": result["code"],
            "metadata": result["metadata"],
            "timestamp": datetime.now().isoformat(),
            "clinical_query": clinical_query,
            "problem_type": problem_type
        }
        
        return jsonify({
            "success": True,
            "code_id": code_id,
            "code": result["code"],
            "metadata": result["metadata"],
            "message": "代码生成成功"
        })
        
    except Exception as e:
        return jsonify({
            "error": f"代码生成失败: {str(e)}",
            "success": False
        }), 500

@app.route('/api/execute-code', methods=['POST'])
def execute_code():
    """
    执行代码接口（简化版，只返回模拟结果）
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "请求体不能为空"}), 400
        
        code_id = data.get('code_id')
        patient_id = data.get('patient_id', 'test-patient-123')
        
        # 模拟执行结果
        result = {
            "success": True,
            "patient_id": patient_id,
            "execution_time": "0.5s",
            "matches_found": 2,
            "matches": [
                {
                    "text": "患者男性，65岁，因反复咳嗽、咳痰10年入院。",
                    "age": 65,
                    "qualifies": True,
                    "reason": "年龄小于75岁"
                },
                {
                    "text": "患者基本信息：年龄68岁，性别男。",
                    "age": 68,
                    "qualifies": True,
                    "reason": "年龄小于75岁"
                }
            ],
            "summary": "找到2名符合条件的患者"
        }
        
        return jsonify({
            "success": True,
            "result": result,
            "message": "代码执行成功（模拟结果）"
        })
        
    except Exception as e:
        return jsonify({
            "error": f"代码执行失败: {str(e)}",
            "success": False
        }), 500

@app.route('/api/test-examples', methods=['GET'])
def get_test_examples():
    """获取测试示例"""
    examples = {
        "age_example": {
            "clinical_query": "年龄＜75岁",
            "problem_type": "age",
            "description": "年龄筛选示例"
        },
        "smoking_example": {
            "clinical_query": "每日吸烟＞5支",
            "problem_type": "smoking",
            "description": "吸烟状态筛选示例"
        },
        "surgery_example": {
            "clinical_query": "肛门手术患者",
            "problem_type": "surgery",
            "description": "手术筛选示例"
        }
    }
    
    return jsonify({
        "success": True,
        "examples": examples,
        "count": len(examples)
    })

if __name__ == '__main__':
    print("启动医学NLP代码自动生成Agent后端服务（简化版）...")
    print(f"服务地址: http://localhost:5000")
    print("API端点:")
    print("  GET  /              - 服务信息")
    print("  GET  /api/health    - 健康检查")
    print("  GET  /api/test-examples - 测试示例")
    print("  POST /api/generate-code - 生成NLP代码")
    print("  POST /api/execute-code  - 执行代码")
    
    app.run(host='0.0.0.0', port=5000, debug=True)