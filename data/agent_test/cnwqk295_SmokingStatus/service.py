# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个
from typing import Dict, Optional

# 时间格式样例
# 2023-05-26T22:36:00Z
FHIR_DATE_TIME_PATTERN = '%Y-%m-%dT%H:%M:%S.%fZ'

# ***** 这个函数一定要有  *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        return data['targetId']
    except Exception as e:
        print(f"Error getting paperless doc ID for patient {prid}: {str(e)}")
        return None

def filter_resources_without_reference_date_system(fhir_service_base_url):
    """
    筛选符合吸烟状态标准的患者，不考虑参考日期系统
    """
    # 获取符合吸烟状态Profile的所有Observation
    profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk295-smokingstatus"
    search_url = f"{fhir_service_base_url}/Observation?_profile={profile_url}&_count=100"
    
    try:
        response = requests.get(search_url)
        response.raise_for_status()
        bundle = response.json()
        
        if bundle.get("resourceType") != "Bundle" or "entry" not in bundle:
            return []
            
        observations = [entry["resource"] for entry in bundle.get("entry", [])]
        return observations
        
    except Exception as e:
        print(f"Error fetching observations: {str(e)}")
        return []

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = None):
    """
    从FHIR数据库获取符合临床研究标准的患者数据
    
    Args:
        fhir_service_base_url: FHIR服务基础URL
        anchor_dates: 锚点日期字典（本场景不使用）
        
    Returns:
        list: 符合标准的患者列表
    """
    if anchor_dates is None:
        anchor_dates = {}
    
    # Check if FHIR service is ready
    fhir_api_metadata = fhir_service_base_url + '/metadata'
    try:
        metadata_response = requests.get(fhir_api_metadata)
        if metadata_response.status_code != 200:
            print("FHIR service is not ready")
            return []
    except requests.exceptions.RequestException as e:
        print(f"Failed to connect to FHIR service: {str(e)}")
        return []

    # 临床研究标准
    ct_criterion = {
        "id": "s2760",
        "label": "Smoking Status",
        "text_Chinese": " 3)既往三个月内每天吸烟大于5支，或不能保证试验期间停止吸烟者；",
        "text_English": " 3) HIV antibody test positive or syphilis spiral antibody test positive;"
    }
    
    # 获取所有吸烟状态观察
    observations = filter_resources_without_reference_date_system(fhir_service_base_url)
    
    # 符合条件的患者集合
    qualified_patients = {}
    current_time = datetime.datetime.now()
    
    for obs in observations:
        # 检查观察是否在三个月内
        effective_period = obs.get("effectivePeriod", {})
        start_time_str = effective_period.get("start")
        
        if not start_time_str:
            continue
            
        try:
            # 解析时间字符串
            if '.' in start_time_str and 'Z' in start_time_str:
                start_time = datetime.datetime.strptime(start_time_str, FHIR_DATE_TIME_PATTERN)
            else:
                # 尝试其他常见格式
                start_time = datetime.datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
            
            # 检查是否在三个月内
            three_months_ago = current_time - datetime.timedelta(days=90)
            if start_time < three_months_ago:
                continue
                
        except ValueError:
            # 如果时间格式解析失败，跳过此观察
            continue
        
        # 检查组件
        components = obs.get("component", [])
        cigarettes_per_day = None
        cessation_guarantee = None
        
        for comp in components:
            code = comp.get("code", {}).get("coding", [{}])[0]
            code_system = code.get("system", "")
            code_code = code.get("code", "")
            
            if code_system == "http://localhost:3456/api/terminology/CodeSystem/cnwqk295-smokingcs":
                if code_code == "number-of-cigarettes-per-day":
                    value_quantity = comp.get("valueQuantity", {})
                    cigarettes_per_day = value_quantity.get("value")
                elif code_code == "smoking-cessation-guarantee":
                    value_codeable = comp.get("valueCodeableConcept", {}).get("coding", [{}])[0]
                    cessation_guarantee = value_codeable.get("code")
        
        # 检查是否符合标准
        # 标准: 每天吸烟大于5支 或 不能保证停止吸烟
        meets_criteria = (
            (cigarettes_per_day is not None and cigarettes_per_day > 5) or
            cessation_guarantee == "cannot-guarantee"
        )
        
        if meets_criteria:
            # 获取患者ID
            subject_ref = obs.get("subject", {}).get("reference", "")
            if subject_ref.startswith("Patient/"):
                patient_id = subject_ref.split("/")[1]
                
                # 如果患者尚未在结果中，获取患者详细信息
                if patient_id not in qualified_patients:
                    patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
                    try:
                        patient_response = requests.get(patient_url)
                        patient_response.raise_for_status()
                        patient_data = patient_response.json()
                        
                        # 获取患者基本信息
                        name_parts = []
                        for name in patient_data.get("name", []):
                            if "text" in name:
                                name_parts.append(name["text"])
                            else:
                                given = " ".join(name.get("given", []))
                                family = name.get("family", "")
                                name_parts.append(f"{family} {given}".strip())
                        
                        patient_name = name_parts[0] if name_parts else "未知"
                        
                        # 添加到合格患者列表
                        qualified_patients[patient_id] = {
                            "id": patient_id,
                            "name": patient_name,
                            "gender": patient_data.get("gender", "unknown"),
                            "birthDate": patient_data.get("birthDate", ""),
                            "pxid": get_paperless_doc_id(patient_id),
                            "detailsUrl": f"/app/timeline/patient?rid=Patient/{patient_id}"
                        }
                    except Exception as e:
                        print(f"Error fetching patient data for {patient_id}: {str(e)}")
    
    # 转换为列表并返回
    return list(qualified_patients.values())

if __name__ == '__main__':
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu4"
    patient_data = get_data_from_fhir_database(fhir_api_base)
    if patient_data is None:
        print('执行过程中出现问题')
    else:
        if len(patient_data) == 0:
            print('没有查到符合标准的患者')
        else:
            print(f'有{len(patient_data)}名患者符合标准')
            for patient in patient_data:
                print(f"患者ID: {patient['id']}, 姓名: {patient['name']}, 文档ID: {patient['pxid']}")