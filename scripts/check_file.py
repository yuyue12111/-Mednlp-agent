#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查HTML文件完整性
"""

import os

def check_html_file(filepath):
    """检查HTML文件是否完整"""
    print(f"检查文件: {filepath}")
    print(f"文件大小: {os.path.getsize(filepath)} 字节")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 检查是否以</html>结尾
    if content.strip().endswith('</html>'):
        print("✓ 文件完整，以</html>结尾")
    elif content.strip().endswith('</script>'):
        print("✓ 文件完整，以</script>结尾")
    else:
        print("✗ 文件可能不完整")
        print(f"最后50个字符: {repr(content[-50:])}")
    
    # 检查是否有未闭合的标签
    if '<script>' in content and '</script>' not in content:
        print("⚠ 警告: <script>标签未闭合")
    
    if '<html>' in content and '</html>' not in content:
        print("⚠ 警告: <html>标签未闭合")
    
    # 查找文件结尾
    lines = content.split('\n')
    print(f"总行数: {len(lines)}")
    print("最后5行:")
    for i in range(max(0, len(lines)-5), len(lines)):
        print(f"{i+1}: {lines[i][:100]}")

if __name__ == '__main__':
    check_html_file('demo_frontend/index_simple.html')