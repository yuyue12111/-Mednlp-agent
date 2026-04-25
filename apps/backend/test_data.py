# -*- coding: utf-8 -*-
"""
测试数据 - 患者病历数据
包含5个患者的非结构化临床文本，用于演示NLP代码生成系统
"""

# 患者1: 肝硬化患者 - 吸烟相关 (测试否定检测)
PATIENT_001 = {
    "patient_id": "P001",
    "name": "患者A",
    "case_reports": [
        {"topic": "主诉", "text": "患者因呕血3小时急诊入院。", "timestamp": "2023-10-15T08:30:00Z"},
        {"topic": "现病史", "text": "患者3小时前无明显诱因出现呕血，量约500ml，色鲜红，伴头晕乏力。", "timestamp": "2023-10-15T08:35:00Z"},
        {"topic": "既往史", "text": "患者有高血压病史10年，规律服用降压药，血压控制尚可。否认糖尿病病史。", "timestamp": "2023-10-15T09:00:00Z"},
        {"topic": "个人史", "text": "患者吸烟30年，每日吸烟20支。偶有少量饮酒。", "timestamp": "2023-10-15T09:05:00Z"},
        {"topic": "婚育史", "text": "已婚，育有1子。", "timestamp": "2023-10-15T09:10:00Z"},
        {"topic": "诊断", "text": "肝硬化合并食管胃底静脉曲张破裂出血。", "timestamp": "2023-10-15T10:00:00Z"},
        {"topic": "手术史", "text": "患者5年前因胆囊结石行腹腔镜胆囊切除术。", "timestamp": "2023-10-15T10:15:00Z"}
    ]
}

# 患者2: 糖尿病患者 - 不吸烟 (测试否定检测)
PATIENT_002 = {
    "patient_id": "P002",
    "name": "患者B",
    "case_reports": [
        {"topic": "主诉", "text": "在例行体检中发现肝脏存在包块。", "timestamp": "2023-09-08T23:02:00Z"},
        {"topic": "现病史", "text": "患者无不适症状，体检B超发现肝右叶约2cm占位，无腹痛腹胀，无恶心呕吐。", "timestamp": "2023-09-08T23:05:00Z"},
        {"topic": "既往史", "text": "患者有2型糖尿病病史5年，口服二甲双胍控制血糖。否认高血压病史。", "timestamp": "2023-09-09T08:30:00Z"},
        {"topic": "个人史", "text": "患者不吸烟。也不饮酒。作息规律。", "timestamp": "2023-09-09T08:35:00Z"},
        {"topic": "家族史", "text": "父亲有肝癌病史，母亲有糖尿病病史。", "timestamp": "2023-09-09T08:40:00Z"},
        {"topic": "诊断", "text": "肝脏占位性质待查，2型糖尿病。", "timestamp": "2023-09-10T10:00:00Z"}
    ]
}

# 患者3: 膀胱癌患者 - 饮酒 + 手术 (测试多topic)
PATIENT_003 = {
    "patient_id": "P003",
    "name": "患者C",
    "case_reports": [
        {"topic": "主诉", "text": "患者因间断性肉眼血尿1月余入院。", "timestamp": "2023-11-01T14:00:00Z"},
        {"topic": "现病史", "text": "患者1月前无明显诱因出现肉眼血尿，色暗红，伴尿频尿急，无尿痛，无发热。", "timestamp": "2023-11-01T14:05:00Z"},
        {"topic": "既往史", "text": "患者有长期饮酒史，每日饮白酒约100ml。有高血压病史3年。", "timestamp": "2023-11-01T15:00:00Z"},
        {"topic": "个人史", "text": "患者吸烟20年，每日吸烟10支。", "timestamp": "2023-11-01T15:05:00Z"},
        {"topic": "诊断", "text": "膀胱肿瘤，肌层浸润性膀胱尿路上皮癌（T2期）。", "timestamp": "2023-11-03T10:00:00Z"},
        {"topic": "手术史", "text": "患者10年前曾行痔疮手术。无其他手术史。", "timestamp": "2023-11-03T11:00:00Z"}
    ]
}

# 患者4: 冠心病患者 - 曾吸烟 + 放疗 (测试曾吸烟检测)
PATIENT_004 = {
    "patient_id": "P004",
    "name": "患者D",
    "case_reports": [
        {"topic": "主诉", "text": "患者因胸闷胸痛2小时急诊入院。", "timestamp": "2023-11-20T06:30:00Z"},
        {"topic": "现病史", "text": "患者2小时前活动中出现胸骨后压榨性疼痛，伴大汗淋漓，休息后不能缓解。", "timestamp": "2023-11-20T06:35:00Z"},
        {"topic": "既往史", "text": "患者有冠心病病史5年，4年前曾行冠状动脉支架植入术。有高血压病史10年。", "timestamp": "2023-11-20T07:00:00Z"},
        {"topic": "个人史", "text": "患者曾吸烟30年，戒烟5年。无饮酒史。", "timestamp": "2023-11-20T07:05:00Z"},
        {"topic": "治疗史", "text": "患者3年前因肺癌接受放疗治疗。", "timestamp": "2023-11-20T07:10:00Z"},
        {"topic": "诊断", "text": "急性心肌梗死，冠心病。", "timestamp": "2023-11-20T10:00:00Z"}
    ]
}

# 患者5: 胃食管反流患者 - 年轻女性 (测试症状检测)
PATIENT_005 = {
    "patient_id": "P005",
    "name": "患者E",
    "case_reports": [
        {"topic": "主诉", "text": "患者因反酸烧心3月余就诊。", "timestamp": "2023-10-25T09:00:00Z"},
        {"topic": "现病史", "text": "患者3月余前开始出现反酸，伴有胸骨后灼痛，平卧时症状加重，睡眠时偶有呛咳。", "timestamp": "2023-10-25T09:05:00Z"},
        {"topic": "既往史", "text": "患者否认高血压、糖尿病病史。否认手术史。", "timestamp": "2023-10-25T09:30:00Z"},
        {"topic": "个人史", "text": "患者不吸烟。偶尔少量饮酒。无特殊不良嗜好。", "timestamp": "2023-10-25T09:35:00Z"},
        {"topic": "诊断", "text": "胃食管反流病。", "timestamp": "2023-10-27T10:00:00Z"}
    ]
}

# 汇总所有患者数据
ALL_PATIENTS = [PATIENT_001, PATIENT_002, PATIENT_003, PATIENT_004, PATIENT_005]

# 生成扁平化的case_reports列表 (用于数据库)
def get_all_case_reports():
    """获取所有患者的case_reports列表"""
    all_reports = []
    for patient in ALL_PATIENTS:
        for report in patient["case_reports"]:
            all_reports.append({
                "patient_id": patient["patient_id"],
                "patient_name": patient["name"],
                "topic": report["topic"],
                "text": report["text"],
                "timestamp": report["timestamp"]
            })
    return all_reports

# 根据patient_id获取患者数据
def get_patient_by_id(patient_id):
    """根据患者ID获取患者数据"""
    for patient in ALL_PATIENTS:
        if patient["patient_id"] == patient_id:
            return patient
    return None

# 根据topic筛选case_reports
def get_case_reports_by_topic(topic):
    """根据topic筛选case_reports"""
    result = []
    for patient in ALL_PATIENTS:
        for report in patient["case_reports"]:
            if report["topic"] == topic:
                result.append({
                    "patient_id": patient["patient_id"],
                    "patient_name": patient["name"],
                    **report
                })
    return result

if __name__ == "__main__":
    # 测试数据
    print("=" * 60)
    print("测试数据概览")
    print("=" * 60)
    print(f"患者数量: {len(ALL_PATIENTS)}")
    print()
    
    for patient in ALL_PATIENTS:
        print(f"【{patient['patient_id']}】{patient['name']}")
        for report in patient["case_reports"]:
            print(f"  [{report['topic']}] {report['text'][:30]}...")
        print()
