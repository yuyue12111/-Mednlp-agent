# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个
from typing import Dict, Optional

# 时间格式样例
# 2023-05-26T22:36:00Z
FHIR_DATE_TIME_PATTERN = '%Y-%m-%dT%H:%M:%S.%fZ'

# ***** 这个函数一定要有  *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    data = requests.get(url).json()
    return data['targetId']

def filter_resources_without_reference_date_system(fhir_service_base_url):
    # 搜索肝功能不全的Observation
    liver_insufficiency_url = f"{fhir_service_base_url}/Observation?_profile=http://localhost:3456/api/terminology/Profile/cnwqk845-LiverFunctionStatus&value-concept=http://localhost:3456/api/terminology/CodeSystem/cnwqk845-FunctionStatusCS|insufficiency"
    liver_response = requests.get(liver_insufficiency_url)
    
    # 搜索肾功能不全的Observation
    renal_insufficiency_url = f"{fhir_service_base_url}/Observation?_profile=http://localhost:3456/api/terminology/Profile/cnwqk845-RenalFunctionStatus&value-concept=http://localhost:3456/api/terminology/CodeSystem/cnwqk845-FunctionStatusCS|insufficiency"
    renal_response = requests.get(renal_insufficiency_url)
    
    # 合并结果
    resources = []
    
    if liver_response.status_code == 200:
        liver_bundle = liver_response.json()
        if 'entry' in liver_bundle:
            resources.extend([entry['resource'] for entry in liver_bundle['entry']])
    
    if renal_response.status_code == 200:
        renal_bundle = renal_response.json()
        if 'entry' in renal_bundle:
            resources.extend([entry['resource'] for entry in renal_bundle['entry']])
    
    return resources

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = {}):
    # Check if FHIR service is ready
    fhir_api_metadata = fhir_service_base_url + '/metadata'
    try:
        metadata_response = requests.get(fhir_api_metadata)
        if metadata_response.status_code != 200:
            print("FHIR service is not ready")
            return None
    except requests.exceptions.RequestException:
        print("Failed to connect to FHIR service")
        return None

    patients_dict = {}
    ct_criterion = {
        "id": "s252",
        "label": "Organ or Tissue Status",
        "text_Chinese": " （6）肝功和肾功能不全的患者；",
        "text_English": " (6) patients with liver function and renal insufficiency;"
    }
    
    # 获取所有肝功能和肾功能不全的Observation资源
    resources = filter_resources_without_reference_date_system(fhir_service_base_url)
    
    # 按患者分组资源
    patient_observations = {}
    for resource in resources:
        if 'subject' in resource and 'reference' in resource['subject']:
            patient_ref = resource['subject']['reference']
            if patient_ref.startswith('Patient/'):
                patient_id = patient_ref.split('/')[1]
                if patient_id not in patient_observations:
                    patient_observations[patient_id] = {'liver': False, 'renal': False}
                
                # 检查是肝功能还是肾功能不全
                if 'meta' in resource and 'profile' in resource['meta']:
                    profiles = resource['meta']['profile']
                    if 'http://localhost:3456/api/terminology/Profile/cnwqk845-LiverFunctionStatus' in profiles:
                        patient_observations[patient_id]['liver'] = True
                    elif 'http://localhost:3456/api/terminology/Profile/cnwqk845-RenalFunctionStatus' in profiles:
                        patient_observations[patient_id]['renal'] = True
    
    # 筛选同时有肝功能和肾功能不全的患者
    eligible_patients = []
    for patient_id, status in patient_observations.items():
        if status['liver'] and status['renal']:
            # 获取患者详细信息
            patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
            patient_response = requests.get(patient_url)
            
            if patient_response.status_code == 200:
                patient_data = patient_response.json()
                eligible_patients.append({
                    'prid': f"Patient/{patient_id}",
                    'name': get_patient_name(patient_data),
                    'gender': patient_data.get('gender', 'unknown'),
                    'birthDate': patient_data.get('birthDate', ''),
                    'pxid': get_paperless_doc_id(patient_id),
                    'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
                })
    
    return eligible_patients

def get_patient_name(patient_data):
    """从患者资源中提取姓名"""
    if 'name' in patient_data:
        for name in patient_data['name']:
            if 'text' in name:
                return name['text']
            elif 'given' in name and 'family' in name:
                given = ' '.join(name['given'])
                return f"{given} {name['family']}"
    return "Unknown"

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