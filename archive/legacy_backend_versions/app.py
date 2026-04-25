#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
医学NLP代码自动生成Agent后端服务
基于Flask的Web API，提供代码生成和执行功能
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import sys
import json
import uuid
import tempfile
import subprocess
from datetime import datetime
from typing import List, Dict, Any, Optional

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from simple_code_generator import SimpleCodeGenerator
from fhir_generator import FHIRBundleGenerator

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# 初始化组件
code_generator = SimpleCodeGenerator()
fhir_generator = FHIRBundleGenerator()

# 存储生成的代码（简单内存存储，生产环境应使用数据库）
generated_codes = {}

@app.route('/')
def index():
    """首页"""
    return jsonify({
        "status": "running",
        "service": "医学NLP代码自动生成Agent后端",
        "version": "1.0.0",
        "endpoints": {
            "/api/generate-code": "生成NLP代码",
            "/api/execute-code": "执行代码并生成FHIR Bundle",
            "/api/test-examples": "获取测试示例",
            "/api/health": "健康检查"
        }
    })

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查接口"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "medical-nlp-agent-backend"
    })

@app.route('/api/generate-code', methods=['POST'])
def generate_code():
    """
    生成NLP代码接口
    请求体：
    {
        "clinical_query": "年龄＜75岁",
        "problem_type": "age",  # age, smoking, surgery, etc.
        "emr_data": [...]  # 可选，模拟EMR数据
    }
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
    执行代码并生成FHIR Bundle接口
    请求体：
    {
        "code_id": "生成的代码ID",  # 或直接提供代码
        "code": "Python代码",  # 可选，如果提供code_id则忽略
        "patient_id": "test-patient-123",
        "case_reports": [...]  # 病历数据
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "请求体不能为空"}), 400
        
        code_id = data.get('code_id')
        code_content = data.get('code')
        patient_id = data.get('patient_id', 'test-patient-123')
        case_reports = data.get('case_reports', [])
        
        # 获取代码
        if code_id and code_id in generated_codes:
            code_content = generated_codes[code_id]["code"]
        elif not code_content:
            return jsonify({"error": "需要提供代码ID或代码内容"}), 400
        
        # 执行代码
        result = execute_python_code(
            code=code_content,
            patient_id=patient_id,
            case_reports=case_reports
        )
        
        return jsonify({
            "success": True,
            "result": result,
            "message": "代码执行成功"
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
            "description": "年龄筛选示例",
            "emr_data": [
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
        },
        "smoking_example": {
            "clinical_query": "每日吸烟＞5支",
            "problem_type": "smoking",
            "description": "吸烟状态筛选示例",
            "emr_data": [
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
        },
        "surgery_example": {
            "clinical_query": "肛门手术患者",
            "problem_type": "surgery",
            "description": "手术筛选示例",
            "emr_data": [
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
        }
    }
    
    return jsonify({
        "success": True,
        "examples": examples,
        "count": len(examples)
    })

def execute_python_code(code: str, patient_id: str, case_reports: List[Dict]) -> Dict:
    """
    在安全环境中执行Python代码
    
    Args:
        code: Python代码
        patient_id: 患者ID
        case_reports: 病历数据
        
    Returns:
        执行结果
    """
    # 创建临时文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
        # 添加必要的导入和包装代码
        full_code = f"""# -*- coding: utf-8 -*-
import sys
import json
import traceback

# 重定向输出
class OutputCapture:
    def __init__(self):
        self.output = []
    
    def write(self, text):
        self.output.append(text)
    
    def get_output(self):
        return ''.join(self.output)

output_capture = OutputCapture()
sys.stdout = output_capture
sys.stderr = output_capture

# 用户代码
{code}

# 执行测试
try:
    # 创建生成器实例
    generator = FHIRResourceBundleGenerator(fhir_api_base="http://localhost:3456/api/fhir/baseDstu3")
    
    # 测试用例
    test_case_reports = {json.dumps(case_reports, ensure_ascii=False)}
    
    # 生成FHIR Bundle
    bundle = generator.parse_clinical_text_to_fhir_bundle("{patient_id}", test_case_reports)
    
    # 输出结果
    result = {{
        "success": True,
        "bundle": bundle,
        "output": output_capture.get_output()
    }}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
except Exception as e:
    error_result = {{
        "success": False,
        "error": str(e),
        "traceback": traceback.format_exc(),
        "output": output_capture.get_output()
    }}
    print(json.dumps(error_result, ensure_ascii=False, indent=2))
"""
        f.write(full_code)
        temp_file = f.name
    
    try:
        # 执行代码
        result = subprocess.run(
            [sys.executable, temp_file],
            capture_output=True,
            text=True,
            timeout=30,  # 30秒超时
            encoding='utf-8'
        )
        
        # 解析输出
        output = result.stdout + result.stderr
        
        # 尝试解析JSON输出
        try:
            # 查找JSON输出
            lines = output.strip().split('\n')
            for line in reversed(lines):
                if line.strip().startswith('{'):
                    return json.loads(line.strip())
        except:
            pass
        
        # 如果无法解析JSON，返回原始输出
        return {
            "success": result.returncode == 0,
            "output": output,
            "returncode": result.returncode
        }
        
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "error": "代码执行超时（30秒）",
            "output": ""
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "output": ""
        }
    finally:
        # 清理临时文件
        try:
            os.unlink(temp_file)
        except:
            pass

if __name__ == '__main__':
    print("启动医学NLP代码自动生成Agent后端服务...")
    print(f"服务地址: http://localhost:5000")
    print("API端点:")
    print("  GET  /              - 服务信息")
    print("  GET  /api/health    - 健康检查")
    print("  GET  /api/test-examples - 测试示例")
    print("  POST /api/generate-code - 生成NLP代码")
    print("  POST /api/execute-code  - 执行代码")
    
    app.run(host='0.0.0.0', port=5000, debug=True)