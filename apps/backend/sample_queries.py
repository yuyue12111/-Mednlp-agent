# -*- coding: utf-8 -*-
"""
筛选标准测试用例
用于演示NLP代码生成系统
"""

# 8条代表性筛选标准
SAMPLE_QUERIES = [
    {
        "id": "s15447",
        "label": "Age",
        "text_Chinese": "年龄＜75岁",
        "description": "年龄筛选 - 提取并判断年龄是否小于75岁",
        "test_case": {
            "patients": ["P001", "P002", "P003", "P004", "P005"],
            "expected_match": ["P001: 65岁", "P002: 体检发现(年龄未知-需从上下文推断)", "P003: 需推断"]
        }
    },
    {
        "id": "s2930",
        "label": "Smoking Status",
        "text_Chinese": "不吸烟",
        "description": "吸烟状态筛选 - 否定检测核心测试用例",
        "test_case": {
            "patients": ["P001", "P002", "P003", "P004", "P005"],
            "expected_match": ["P002: '患者不吸烟'", "P005: '患者不吸烟'"],
            "key_point": "否定检测 - P002和P005明确说'不吸烟'，应该被识别为非吸烟者"
        }
    },
    {
        "id": "s2760",
        "label": "Smoking Status",
        "text_Chinese": "每天吸烟大于5支",
        "description": "吸烟量筛选 - 每日吸烟量>5支",
        "test_case": {
            "patients": ["P001", "P002", "P003", "P004", "P005"],
            "expected_match": ["P001: 每日吸烟20支", "P003: 每日吸烟10支", "P004: 曾吸烟30年(已戒烟)"],
            "key_point": "吸烟量检测 + 曾吸烟者 vs 当前吸烟者"
        }
    },
    {
        "id": "s23585",
        "label": "Therapy or Surgery",
        "text_Chinese": "肛门手术患者",
        "description": "手术筛选 - 肛门相关手术",
        "test_case": {
            "patients": ["P001", "P002", "P003", "P004", "P005"],
            "expected_match": ["P003: '曾行痔疮手术'"],
            "key_point": "手术类型检测 - 痔疮属于肛门手术范畴"
        }
    },
    {
        "id": "s25779",
        "label": "Symptom",
        "text_Chinese": "胃食管反流病相关症状",
        "description": "症状筛选 - 胃食管反流症状",
        "test_case": {
            "patients": ["P005"],
            "expected_match": ["P005: 反酸+胸骨后灼痛+平卧呛咳"],
            "key_point": "症状组合检测"
        }
    },
    {
        "id": "s6",
        "label": "Disease",
        "text_Chinese": "肝硬化合并食管胃底静脉曲张",
        "description": "诊断筛选 - 特定疾病诊断",
        "test_case": {
            "patients": ["P001"],
            "expected_match": ["P001: '肝硬化合并食管胃底静脉曲张破裂出血'"],
            "key_point": "诊断关键词检测"
        }
    },
    {
        "id": "s305",
        "label": "Organ or Tissue Status",
        "text_Chinese": "无明显肝肾功能异常",
        "description": "器官状态筛选 - 肝肾功能正常",
        "test_case": {
            "patients": ["P001", "P002", "P003", "P004", "P005"],
            "expected_match": ["需根据具体文本判断"],
            "key_point": "否定检测 + 器官功能状态"
        }
    },
    {
        "id": "s21004",
        "label": "Therapy or Surgery",
        "text_Chinese": "接受放疗的患者",
        "description": "治疗筛选 - 放射治疗",
        "test_case": {
            "patients": ["P004"],
            "expected_match": ["P004: '因肺癌接受放疗治疗'"],
            "key_point": "治疗方式检测"
        }
    }
]

# 非结构化临床文本示例 (用户可直接粘贴)
SAMPLE_CLINICAL_TEXT = """
患者男性，65岁，因呕血3小时急诊入院。

【现病史】
患者3小时前无明显诱因出现呕血，量约500ml，色鲜红，伴头晕乏力。

【既往史】
患者有高血压病史10年，规律服用降压药，血压控制尚可。否认糖尿病病史。

【个人史】
患者吸烟30年，每日吸烟20支。偶有少量饮酒。已婚，育有1子。

【诊断】
肝硬化合并食管胃底静脉曲张破裂出血。

【手术史】
患者5年前因胆囊结石行腹腔镜胆囊切除术。

【治疗】
给予止血、抑酸、补液等对症支持治疗。
"""

# 简短示例文本 (用于快速测试)
SHORT_CLINICAL_TEXT = """
主诉：患者因反酸烧心3月余就诊。
现病史：患者3月余前开始出现反酸，伴有胸骨后灼痛，平卧时症状加重，睡眠时偶有呛咳。
既往史：患者否认高血压、糖尿病病史。否认手术史。
个人史：患者不吸烟。偶尔少量饮酒。
诊断：胃食管反流病。
"""

# 否定检测专用测试文本
NEGATION_TEST_TEXT = """
患者男性，68岁，因体检发现肝脏占位入院。

既往史：患者有10年吸烟史，每日吸烟20支。否认高血压病史。否认糖尿病病史。

个人史：患者不吸烟，也从不饮酒。

婚育史：已婚，育有1子。

诊断：肝脏占位性质待查。
"""

if __name__ == "__main__":
    print("=" * 60)
    print("筛选标准测试用例")
    print("=" * 60)
    
    for q in SAMPLE_QUERIES:
        print(f"\n【{q['id']}】{q['label']}")
        print(f"  筛选条件: {q['text_Chinese']}")
        print(f"  说明: {q['description']}")
        print(f"  预期匹配: {', '.join(q['test_case']['expected_match'])}")
