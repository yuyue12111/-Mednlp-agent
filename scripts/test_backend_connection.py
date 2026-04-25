#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试后端连接
"""

import requests
import json

def test_backend():
    """测试后端服务"""
    print("测试医学NLP代码自动生成Agent后端服务连接...")
    print("=" * 60)
    
    # 测试健康检查端点
    print("1. 测试健康检查端点 /api/health...")
    try:
        response = requests.get('http://localhost:5000/api/health', timeout=5)
        print(f"状态码: {response.status_code}")
        print(f"响应内容: {response.text}")
        
        if response.status_code == 200:
            print("✓ 健康检查通过")
        else:
            print("✗ 健康检查失败")
            return False
    except Exception as e:
        print(f"✗ 连接失败: {e}")
        return False
    
    # 测试首页
    print("\n2. 测试首页 /...")
    try:
        response = requests.get('http://localhost:5000/', timeout=5)
        print(f"状态码: {response.status_code}")
        data = response.json()
        print(f"服务信息: {data.get('service')}")
        print(f"版本: {data.get('version')}")
        print("✓ 首页访问成功")
    except Exception as e:
        print(f"✗ 首页访问失败: {e}")
        return False
    
    # 测试测试示例端点
    print("\n3. 测试测试示例端点 /api/test-examples...")
    try:
        response = requests.get('http://localhost:5000/api/test-examples', timeout=5)
        print(f"状态码: {response.status_code}")
        data = response.json()
        print(f"示例数量: {data.get('count')}")
        print("✓ 测试示例端点访问成功")
    except Exception as e:
        print(f"✗ 测试示例端点访问失败: {e}")
        return False
    
    # 测试代码生成端点
    print("\n4. 测试代码生成端点 /api/generate-code...")
    try:
        test_data = {
            "clinical_query": "年龄＜75岁",
            "problem_type": "age",
            "emr_data": [
                {
                    "text": "患者男性，65岁，因反复咳嗽、咳痰10年入院。",
                    "timestamp": "2023-10-15T08:30:00Z",
                    "topic": "主诉"
                }
            ]
        }
        
        response = requests.post('http://localhost:5000/api/generate-code', 
                                json=test_data, 
                                timeout=10)
        print(f"状态码: {response.status_code}")
        data = response.json()
        
        if data.get('success'):
            print(f"代码生成成功!")
            print(f"代码ID: {data.get('code_id')}")
            print(f"代码行数: {data.get('metadata', {}).get('code_lines', '未知')}")
            print("✓ 代码生成端点测试成功")
            
            # 保存代码ID用于后续测试
            code_id = data.get('code_id')
            return code_id
        else:
            print(f"✗ 代码生成失败: {data.get('error')}")
            return False
    except Exception as e:
        print(f"✗ 代码生成端点测试失败: {e}")
        return False

def test_code_execution(code_id):
    """测试代码执行"""
    print("\n5. 测试代码执行端点 /api/execute-code...")
    try:
        test_data = {
            "code_id": code_id,
            "patient_id": "test-patient-123"
        }
        
        response = requests.post('http://localhost:5000/api/execute-code', 
                                json=test_data, 
                                timeout=10)
        print(f"状态码: {response.status_code}")
        data = response.json()
        
        if data.get('success'):
            print(f"代码执行成功!")
            result = data.get('result', {})
            print(f"找到匹配患者: {result.get('matches_found', 0)}")
            print(f"执行时间: {result.get('execution_time', '未知')}")
            print("✓ 代码执行端点测试成功")
            return True
        else:
            print(f"✗ 代码执行失败: {data.get('error')}")
            return False
    except Exception as e:
        print(f"✗ 代码执行端点测试失败: {e}")
        return False

def main():
    print("医学NLP代码自动生成Agent后端服务测试")
    print("=" * 60)
    
    # 测试后端连接
    code_id = test_backend()
    
    if code_id:
        # 测试代码执行
        test_code_execution(code_id)
    
    print("\n" + "=" * 60)
    print("测试完成!")
    print("\n前端访问地址:")
    print("  1. 修复后的简化版: file:///d:/毕业没设计/医学NLP代码自动生成-项目代码/demo_frontend/index_simple_fixed.html")
    print("  2. 原始版本: file:///d:/毕业没设计/医学NLP代码自动生成-项目代码/demo_frontend/index_simple.html")
    print("\n后端服务地址: http://localhost:5000")
    print("健康检查: http://localhost:5000/api/health")

if __name__ == '__main__':
    main()