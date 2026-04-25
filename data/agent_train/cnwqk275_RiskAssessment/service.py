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
        data = requests.get(url).json()
        return data['targetId']
    except:
        return None

def filter_resources_without_reference_date_system(fhir_service_base_url):
    """查询符合BMI范围条件的Observation资源"""
    # 构建查询URL - 查询符合Profile的Observation
    profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk275-bmi-observation-profile"
    query_url = f"{fhir_service_base_url}/Observation?_profile={profile_url}"
    
    try:
        response = requests.get(query_url)
        if response.status_code != 200:
            print(f"FHIR查询失败: {response.status_code}")
            return []
        
        bundle = response.json()
        if bundle.get("resourceType") != "Bundle" or "entry" not in bundle:
            return []
        
        # 筛选符合BMI范围条件的Observation
        qualified_observations = []
        for entry in bundle.get("entry", []):
            resource = entry.get("resource", {})
            
            # 检查扩展中的定性评估值
            extensions = resource.get("extension", [])
            for ext in extensions:
                if ext.get("url") == "http://localhost:3456/api/terminology/Extension/cnwqk275-bmi-qualitative-extension":
                    value_codeable = ext.get("valueCodeableConcept", {})
                    codings = value_codeable.get("coding", [])
                    for coding in codings:
                        if (coding.get("system") == "http://localhost:3456/api/terminology/CodeSystem/cnwqk275-bmi-qualitative-codesystem" and
                            coding.get("code") == "within-range"):
                            qualified_observations.append(resource)
                            break
        
        return qualified_observations
    except Exception as e:
        print(f"查询FHIR资源时出错: {str(e)}")
        return []

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = {}):
    # Check if FHIR service is ready
    fhir_api_metadata = fhir_service_base_url + '/metadata'
    try:
        metadata_response = requests.get(fhir_api_metadata)
        if metadata_response.status_code != 200:
            print("FHIR service is not ready")
            return None
    except requests.exceptions.RequestException as e:
        print(f"Failed to connect to FHIR service: {str(e)}")
        return None

    # 获取符合BMI条件的Observation资源
    qualified_observations = filter_resources_without_reference_date_system(fhir_service_base_url)
    
    # 提取患者ID并去重
    patient_ids = set()
    for obs in qualified_observations:
        subject_ref = obs.get("subject", {}).get("reference", "")
        if subject_ref.startswith("Patient/"):
            patient_ids.add(subject_ref.split("/")[1])
    
    # 获取患者详细信息
    filtered_patients = []
    for patient_id in patient_ids:
        # 获取患者资源
        patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
        try:
            patient_response = requests.get(patient_url)
            if patient_response.status_code == 200:
                patient_data = patient_response.json()
                
                # 获取paperless_ngx_document_id
                pxid = get_paperless_doc_id(patient_id)
                
                # 构建患者信息字典
                patient_info = {
                    "id": patient_id,
                    "pxid": pxid,
                    "detailsUrl": f"/app/timeline/patient?rid=Patient/{patient_id}",
                    "name": patient_data['name'][0]['text']
                }
                filtered_patients.append(patient_info)
        except Exception as e:
            print(f"获取患者 {patient_id} 信息时出错: {str(e)}")
    
    return filtered_patients

if __name__ == '__main__':
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu4"
    patient_data = get_data_from_fhir_database(fhir_api_base)
    if patient_data is None:
        print('FHIR服务连接失败')
    else:
        if len(patient_data) == 0:
            print('没有查到符合标准的患者')
        else:
            print(f'有{len(patient_data)}名患者符合标准')
            for patient in patient_data:
                print(f"患者ID: {patient['id']}, Paperless文档ID: {patient['pxid']}")