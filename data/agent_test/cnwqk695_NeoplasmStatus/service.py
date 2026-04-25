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
    # 搜索符合肿瘤状态为远处转移的Observation资源
    search_url = f"{fhir_service_base_url}/Observation"
    params = {
        '_profile': 'http://localhost:3456/api/terminology/Profile/cnwqk695-neoplasm-status',
        'value-concept': 'http://localhost:3456/api/terminology/CodeSystem/cnwqk695-neoplasm-status-cs|with_distant_metastasis',
        '_count': 100
    }
    
    try:
        response = requests.get(search_url, params=params)
        print(response.url)
        response.raise_for_status()
        bundle = response.json()
        
        observations = []
        if bundle.get('entry'):
            for entry in bundle['entry']:
                resource = entry.get('resource', {})
                if resource.get('resourceType') == 'Observation':
                    observations.append(resource)
        
        return observations
    except requests.exceptions.RequestException as e:
        print(f"Error searching FHIR database: {e}")
        return []

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = {}):
    # Check if FHIR service is ready
    fhir_api_metadata = fhir_service_base_url + '/metadata'
    try:
        metadata_response = requests.get(fhir_api_metadata)
        if metadata_response.status_code != 200:
            print("FHIR service is not ready")
            return []
    except requests.exceptions.RequestException as e:
        print(f"Failed to connect to FHIR service: {e}")
        return []

    # 获取符合肿瘤状态为远处转移的Observation资源
    observations = filter_resources_without_reference_date_system(fhir_service_base_url)
    
    # 提取唯一的患者ID
    patient_ids = set()
    for obs in observations:
        subject_ref = obs.get('subject', {}).get('reference', '')
        if subject_ref.startswith('Patient/'):
            patient_ids.add(subject_ref.split('/')[1])
    
    # 获取患者详细信息
    filtered_patients = []
    for patient_id in patient_ids:
        # 获取患者资源
        patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
        try:
            response = requests.get(patient_url)
            response.raise_for_status()
            patient_data = response.json()
            
            # 获取paperless_ngx_document_id
            pxid = get_paperless_doc_id(patient_id)
            
            # 构建患者信息字典
            patient_info = {
                'id': patient_id,
                'pxid': pxid,
                'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
            }
            
            # 添加患者基本信息
            name = patient_data.get('name', [{}])[0]
            given = ' '.join(name.get('given', []))
            family = name.get('family', '')
            patient_info['name'] = f"{family}{given}"
            
            birth_date = patient_data.get('birthDate', '')
            patient_info['birthDate'] = birth_date
            
            gender = patient_data.get('gender', '')
            patient_info['gender'] = gender
            
            filtered_patients.append(patient_info)
            
        except requests.exceptions.RequestException as e:
            print(f"Error retrieving patient {patient_id}: {e}")
            continue
    
    return filtered_patients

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