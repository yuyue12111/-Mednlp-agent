# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个
from typing import Dict, Optional
from urllib.parse import urlencode
# 时间格式样例
# 2023-05-26T22:36:00Z
FHIR_DATE_TIME_PATTERN = '%Y-%m-%d'

# ***** 这个函数一定要有  *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            return data.get('targetId', '')
    except Exception as e:
        print(f"Error getting paperless doc ID for patient {prid}: {str(e)}")
    return ''

def filter_resources_without_reference_date_system(fhir_service_base_url):
    """筛选符合ResearchSubject profile的资源"""
    try:
        # 查询符合特定profile的ResearchSubject资源
        profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk925-ResearchSubject"
        url = f"{fhir_service_base_url}/ResearchSubject?_profile={profile_url}"
        response = requests.get(url)
        if response.status_code != 200:
            print(f"Failed to query ResearchSubject: {response.status_code}")
            return []
            
        bundle = response.json()
        if bundle.get("resourceType") != "Bundle" or "entry" not in bundle:
            return []
            
        return bundle["entry"]
    except Exception as e:
        print(f"Error filtering resources: {str(e)}")
        return []

def calculate_age(birth_date_str):
    """根据出生日期计算年龄"""
    try:
        birth_date = datetime.datetime.strptime(birth_date_str, FHIR_DATE_TIME_PATTERN)
        today = datetime.datetime.now()
        age = today.year - birth_date.year
        
        # 调整生日还未到的情况
        if (today.month, today.day) < (birth_date.month, birth_date.day):
            age -= 1
            
        return age
    except:
        return None

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = {}):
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

    patients_dict = {}
    ct_criterion = {
        "id": "s15447",
        "label": "Age",
        "text_Chinese": "1、年龄＜75岁",
        "text_English": "1. Aged &lt;75 years;"
    }
    
    # 获取符合ResearchSubject profile的资源
    research_subject_entries = filter_resources_without_reference_date_system(fhir_service_base_url)
    
    # 处理每个ResearchSubject
    for entry in research_subject_entries:
        resource = entry.get("resource", {})
        if resource.get("resourceType") != "ResearchSubject":
            continue
            
        # 获取引用的Patient
        individual_ref = resource.get("individual", {}).get("reference", "")
        if not individual_ref.startswith("Patient/"):
            continue
            
        patient_id = individual_ref.replace("Patient/", "")
        
        # 如果已经处理过这个患者，跳过
        if patient_id in patients_dict:
            continue
            
        # 获取Patient详细信息
        try:
            patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
            patient_response = requests.get(patient_url)

            if patient_response.status_code != 200:
                continue
                
            patient_data = patient_response.json()
            birth_date = patient_data.get("birthDate")
            
            if not birth_date:
                continue
                
            # 计算年龄
            age = calculate_age(birth_date)
            if age is None or age >= 75:
                continue
                
            # 获取paperless文档ID
            pxid = get_paperless_doc_id(patient_id)
            
            # 添加到结果字典
            patients_dict[patient_id] = {
                "patient_id": patient_id,
                "birth_date": birth_date,
                "age": age,
                "pxid": pxid,
                "detailsUrl": f"/app/timeline/patient?rid=Patient/{patient_id}"
            }
            
        except Exception as e:
            print(f"Error processing patient {patient_id}: {str(e)}")
            continue
    
    # 转换为列表返回
    return list(patients_dict.values())

if __name__ == '__main__':
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu4"
    patient_data = get_data_from_fhir_database(fhir_api_base)
    if patient_data is None:
        print('something wrong during execution')
    else:
        if len(patient_data) == 0:
            print('没有查到符合标准的患者')
        else:
            print(f'有{len(patient_data)}患者符合标准')