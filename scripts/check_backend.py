#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查后端服务状态
"""

import sys
import requests
import socket

def check_port(host='localhost', port=5000):
    """检查端口是否开放"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception as e:
        print(f"端口检查错误: {e}")
        return False

def check_health_endpoint():
    """检查健康检查端点"""
    try:
        response = requests.get('http://localhost:5000/api/health', timeout=5)
        print(f"状态码: {response.status_code}")
        print(f"响应内容: {response.text}")
        return response.status_code == 200
    except requests.exceptions.ConnectionError:
        print("连接错误: 无法连接到后端服务器")
        return False
    except requests.exceptions.Timeout:
        print("连接超时: 后端服务器响应时间过长")
        return False
    except Exception as e:
        print(f"请求错误: {e}")
        return False

def main():
    print("检查医学NLP代码自动生成Agent后端服务状态...")
    print("=" * 60)
    
    # 检查端口
    print("1. 检查端口 5000 是否开放...")
    if check_port():
        print("✓ 端口 5000 已开放")
    else:
        print("✗ 端口 5000 未开放 - 后端服务器可能未启动")
        print("\n建议:")
        print("  1. 启动后端服务器: cd medical_agent_backend && python app.py")
        print("  2. 或使用一键启动脚本: python run_medical_agent_system.py")
        return
    
    # 检查健康检查端点
    print("\n2. 检查健康检查端点 /api/health...")
    if check_health_endpoint():
        print("✓ 后端服务运行正常")
    else:
        print("✗ 后端服务异常")
    
    print("\n" + "=" * 60)
    print("检查完成")

if __name__ == '__main__':
    main()