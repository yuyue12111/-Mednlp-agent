# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个
from typing import Dict, Optional

# ***** 这个函数一定要有  *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        return data.get('targetId', '')
    except requests.exceptions.RequestException as e:
        print(f"Error getting paperless doc ID for patient {prid}: {e}")
        return ''

def filter_resources_without_reference_date_system(fhir_service_base_url):
    # 构建搜索URL，查找符合吸烟状态为"不吸烟"的Observation资源
    search_url = f"{fhir_service_base_url}/Observation"
    params = {
        'code': 'http://loinc.org|72166-2',
        'value-code': 'http://localhost:3456/api/terminology/CodeSystem/cnwqk815-SmokingStatusCodeSystem|non_smoker',
        '_profile': 'http://localhost:3456/api/terminology/Profile/cnwqk815-SmokingStatusProfile',
        '_count': 1000
    }
    
    try:
        response = requests.get(search_url, params=params)
        response.raise_for_status()
        bundle = response.json()
        
        if bundle.get('resourceType') != 'Bundle' or not bundle.get('entry'):
            return []
            
        return bundle['entry']
    except requests.exceptions.RequestException as e:
        print(f"Error searching observations: {e}")
        return []

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = None):
    # Check if FHIR service is ready
    fhir_api_metadata = fhir_service_base_url + '/metadata'
    try:
        metadata_response = requests.get(fhir_api_metadata)
        if metadata_response.status_code != 200:
            print("FHIR service is not ready")
            return None
    except requests.exceptions.RequestException as e:
        print(f"Failed to connect to FHIR service: {e}")
        return None

    # 获取符合吸烟状态的Observation资源
    observations = filter_resources_without_reference_date_system(fhir_service_base_url)
    
    # 提取患者ID并去重
    patient_ids = set()
    for obs_entry in observations:
        obs_resource = obs_entry.get('resource', {})
        subject_ref = obs_resource.get('subject', {}).get('reference', '')
        if subject_ref.startswith('Patient/'):
            patient_ids.add(subject_ref.split('/')[1])
    
    # 获取患者详细信息
    patients_list = []
    for patient_id in patient_ids:
        # 获取患者资源
        patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
        try:
            patient_response = requests.get(patient_url)
            patient_response.raise_for_status()
            patient_data = patient_response.json()
            
            # 获取paperless文档ID
            pxid = get_paperless_doc_id(patient_id)
            
            # 构建患者信息字典
            patient_info = {
                'id': patient_id,
                'pxid': pxid,
                'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}",
                'resource': patient_data
            }
            
            patients_list.append(patient_info)
        except requests.exceptions.RequestException as e:
            print(f"Error retrieving patient {patient_id}: {e}")
    
    return patients_list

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