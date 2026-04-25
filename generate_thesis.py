# -*- coding: utf-8 -*-
"""
本科毕业设计论文Word文档生成脚本
严格按照西南交通大学2026届本科毕业设计论文模板格式要求生成
"""

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
import re

def create_thesis_document():
    """创建完整的论文Word文档"""

    # 创建新文档
    doc = Document()

    # 设置页面格式（根据模板分析）
    section = doc.sections[0]
    section.page_width = Inches(8.268)  # A4宽度
    section.page_height = Inches(11.693)  # A4高度
    section.left_margin = Inches(1.063)  # 左边距 2.7cm
    section.right_margin = Inches(1.063)  # 右边距 2.7cm
    section.top_margin = Inches(1.024)  # 上边距 2.6cm
    section.bottom_margin = Inches(1.024)  # 下边距 2.6cm

    # 读取各章节内容
    chapters = [
        ('第1章', '初稿/第1章_绪论.md'),
        ('第2章', '初稿/第2章_相关技术与理论基础.md'),
        ('第3章', '初稿/第3章_系统需求分析与总体设计.md'),
        ('第4章', '初稿/第4章_核心算法设计与实现.md'),
        ('第5章', '初稿/第5章_系统实现与测试.md'),
    ]

    # 处理每一章
    for chapter_name, file_path in chapters:
        print(f'正在处理{chapter_name}...')
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            add_chapter_to_doc(doc, content)
        except Exception as e:
            print(f'  错误: {e}')

    # 添加结论
    print('正在处理结论...')
    try:
        with open('初稿/结论.md', 'r', encoding='utf-8') as f:
            content = f.read()
        add_conclusion_to_doc(doc, content)
    except Exception as e:
        print(f'  错误: {e}')

    # 添加致谢
    print('正在处理致谢...')
    try:
        with open('初稿/致谢.md', 'r', encoding='utf-8') as f:
            content = f.read()
        add_thanks_to_doc(doc, content)
    except Exception as e:
        print(f'  错误: {e}')

    # 添加参考文献
    print('正在处理参考文献...')
    try:
        with open('初稿/参考文献.md', 'r', encoding='utf-8') as f:
            content = f.read()
        add_references_to_doc(doc, content)
    except Exception as e:
        print(f'  错误: {e}')

    return doc

def add_chapter_to_doc(doc, content):
    """添加章节内容到文档"""

    lines = content.split('\n')
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        # 跳过空行
        if not line:
            i += 1
            continue

        # 处理章标题 (# 第X章)
        if line.startswith('# 第') and '绪' in line or '章' in line:
            # 章标题
            title = line.replace('#', '').strip()
            p = doc.add_paragraph()
            run = p.add_run(title)
            run.font.name = '黑体'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
            run.font.size = Pt(18)  # 黑体18pt
            run.font.bold = True
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(24)
            p.paragraph_format.space_after = Pt(18)

        # 处理一级节标题 (## X.X)
        elif line.startswith('## '):
            title = line.replace('##', '').strip()
            p = doc.add_paragraph()
            run = p.add_run(title)
            run.font.name = '黑体'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
            run.font.size = Pt(16)  # 黑体16pt
            run.font.bold = True
            p.paragraph_format.space_before = Pt(18)
            p.paragraph_format.space_after = Pt(12)

        # 处理二级节标题 (### X.X.X)
        elif line.startswith('### '):
            title = line.replace('###', '').strip()
            p = doc.add_paragraph()
            run = p.add_run(title)
            run.font.name = '黑体'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
            run.font.size = Pt(14)  # 黑体14pt
            run.font.bold = True
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(6)

        # 处理正文段落
        else:
            # 合并多行文本
            text_lines = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith('#'):
                text_lines.append(lines[i].strip())
                i += 1

            text = ' '.join(text_lines)
            if text:
                p = doc.add_paragraph()
                run = p.add_run(text)
                run.font.name = '宋体'
                run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
                run.font.size = Pt(14)  # 宋体14pt（小四）

                # 设置段落格式：首行缩进2字符（24pt），行距1.5倍
                p.paragraph_format.first_line_indent = Pt(24)
                p.paragraph_format.line_spacing = 1.5
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)

            continue  # 已经增加了i，不需要再次增加

        i += 1

def add_conclusion_to_doc(doc, content):
    """添加结论"""
    lines = content.split('\n')

    for line in lines:
        line = line.strip()
        if not line:
            continue

        if line.startswith('# 结'):
            # 结论标题
            p = doc.add_paragraph()
            run = p.add_run('结  论')
            run.font.name = '黑体'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
            run.font.size = Pt(18)
            run.font.bold = True
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(24)
            p.paragraph_format.space_after = Pt(18)
        else:
            p = doc.add_paragraph()
            run = p.add_run(line)
            run.font.name = '宋体'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            run.font.size = Pt(14)
            p.paragraph_format.first_line_indent = Pt(24)
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)

def add_thanks_to_doc(doc, content):
    """添加致谢"""
    lines = content.split('\n')

    for line in lines:
        line = line.strip()
        if not line:
            continue

        if line.startswith('# 致'):
            # 致谢标题
            p = doc.add_paragraph()
            run = p.add_run('致  谢')
            run.font.name = '黑体'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
            run.font.size = Pt(18)
            run.font.bold = True
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(24)
            p.paragraph_format.space_after = Pt(18)
        else:
            p = doc.add_paragraph()
            run = p.add_run(line)
            run.font.name = '宋体'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            run.font.size = Pt(14)
            p.paragraph_format.first_line_indent = Pt(24)
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)

def add_references_to_doc(doc, content):
    """添加参考文献"""
    lines = content.split('\n')

    # 参考文献标题
    p = doc.add_paragraph()
    run = p.add_run('参考文献')
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(18)
    run.font.bold = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(24)
    p.paragraph_format.space_after = Pt(18)

    # 参考文献条目
    for line in lines:
        line = line.strip()
        if not line or line.startswith('#') or line.startswith('['):
            if line.startswith('['):
                p = doc.add_paragraph()
                run = p.add_run(line)
                run.font.name = '宋体'
                run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
                run.font.size = Pt(12)  # 参考文献用小五号
                p.paragraph_format.first_line_indent = Pt(0)  # 悬挂缩进，首行不缩进
                p.paragraph_format.line_spacing = 1.2
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)

if __name__ == '__main__':
    print('='*70)
    print('本科毕业设计论文Word文档生成')
    print('='*70)
    print()

    try:
        doc = create_thesis_document()

        # 保存文档
        output_path = '初稿/基于LLM的医学病历结构化提取逻辑自动生成系统设计与实现.docx'
        doc.save(output_path)
        print()
        print('='*70)
        print(f'[OK] 论文文档已生成: {output_path}')
        print('='*70)
        print()
        print('文档格式说明:')
        print('- 章标题: 黑体 18pt 居中')
        print('- 一级节标题: 黑体 16pt')
        print('- 二级节标题: 黑体 14pt')
        print('- 正文: 宋体 14pt，首行缩进2字符，行距1.5倍')
        print('- 参考文献: 宋体 12pt')
        print('- 页面: A4，页边距2.7cm')
        print()
        print('后续需要手动添加的内容:')
        print('1. 封面信息（学校名称、论文题目等）')
        print('2. 中英文摘要和关键词')
        print('3. 目录（自动生成）')
        print('4. 图表编号和标题')
        print('5. 页眉页脚')
        print('6. 页码')

    except Exception as e:
        print(f'生成失败: {e}')
        import traceback
        traceback.print_exc()
