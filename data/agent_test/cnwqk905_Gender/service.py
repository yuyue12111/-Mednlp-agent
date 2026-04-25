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
    except requests.exceptions.RequestException as e:
        print(f"Error getting paperless doc ID for patient {prid}: {str(e)}")
        return None
    except KeyError:
        print(f"Paperless doc ID not found for patient {prid}")
        return None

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

    # 查询符合性别为男性的Observation资源
    observation_url = f"{fhir_service_base_url}/Observation"
    params = {
        '_profile': 'http://localhost:3456/api/terminology/Profile/cnwqk905-gender-observation',
        'value-concept': 'http://localhost:3456/api/terminology/CodeSystem/cnwqk905-gender-cs|male',
        '_include': 'Observation:subject'
    }
    
    try:
        response = requests.get(observation_url, params=params)
        response.raise_for_status()
        bundle = response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error querying Observations: {str(e)}")
        return None

    patients_dict = {}
    
    if 'entry' in bundle:
        for entry in bundle['entry']:
            resource = entry.get('resource', {})
            if resource.get('resourceType') == 'Observation':
                # 获取患者引用
                subject_ref = resource.get('subject', {}).get('reference', '')
                if subject_ref.startswith('Patient/'):
                    patient_id = subject_ref.split('/')[1]
                    
                    # 如果患者已存在，跳过
                    if patient_id in patients_dict:
                        continue
                    
                    # 获取患者资源
                    patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
                    try:
                        patient_response = requests.get(patient_url)
                        patient_response.raise_for_status()
                        patient_data = patient_response.json()
                    except requests.exceptions.RequestException as e:
                        print(f"Error fetching patient {patient_id}: {str(e)}")
                        continue
                    
                    # 获取paperless doc ID
                    pxid = get_paperless_doc_id(patient_id)
                    
                    # 构建患者信息字典
                    patient_info = {
                        'id': patient_id,
                        'pxid': pxid,
                        'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}",
                        'name': patient_data['name'][0]['text']
                    }
                    
                    patients_dict[patient_id] = patient_info

    # 转换为列表
    filtered_patients = list(patients_dict.values())
    
    return filtered_patients

if __name__ == '__main__':
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu4"
    patient_data = get_data_from_fhir_database(fhir_api_base)
    if patient_data is None:
        print('Something wrong during execution')
    else:
        if len(patient_data) == 0:
            print('没有查到符合标准的患者')
        else:
            print(f'有{len(patient_data)}名患者符合标准')
            for patient in patient_data:
                print(f"患者ID: {patient['id']}, Paperless文档ID: {patient['pxid']}")