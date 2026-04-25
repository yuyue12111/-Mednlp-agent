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
    """
    根据FHIR FSH Profile查询符合条件的Observation资源
    """
    search_url = f"{fhir_service_base_url}/Observation"
    params = {
        '_profile': 'http://localhost:3456/api/terminology/Profile/cnwqk685-neoplasm-status-observation',
        'value-quantity': 'ge70|%',  # 大于等于70%
        'status': 'final',
        '_count': 100  # 每次获取100条记录
    }
    
    try:
        response = requests.get(search_url, params=params)
        response.raise_for_status()
        bundle = response.json()
        
        observations = []
        if 'entry' in bundle:
            for entry in bundle['entry']:
                if 'resource' in entry:
                    observations.append(entry['resource'])
        
        # 处理分页
        while 'link' in bundle:
            next_link = None
            for link in bundle['link']:
                if link.get('relation') == 'next':
                    next_link = link.get('url')
                    break
            
            if next_link:
                response = requests.get(next_link)
                response.raise_for_status()
                bundle = response.json()
                if 'entry' in bundle:
                    for entry in bundle['entry']:
                        if 'resource' in entry:
                            observations.append(entry['resource'])
            else:
                break
        
        return observations
    except requests.exceptions.RequestException as e:
        print(f"Error querying FHIR service: {e}")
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
        print(f"Failed to connect to FHIR service: {e}")
        return None

    # 获取符合条件的Observation资源
    observations = filter_resources_without_reference_date_system(fhir_service_base_url)
    
    # 提取患者ID并去重
    patient_ids = set()
    for obs in observations:
        if 'subject' in obs and 'reference' in obs['subject']:
            patient_ref = obs['subject']['reference']
            if patient_ref.startswith('Patient/'):
                patient_id = patient_ref.split('/')[1]
                patient_ids.add(patient_id)
    
    # 构建患者信息列表
    filtered_patients = []
    for patient_id in patient_ids:
        # 获取患者基本信息
        patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
        try:
            patient_response = requests.get(patient_url)
            patient_response.raise_for_status()
            patient_data = patient_response.json()
            
            # 获取paperless文档ID
            pxid = get_paperless_doc_id(patient_id)
            
            # 构建患者记录
            patient_record = {
                'id': patient_id,
                'pxid': pxid,
                'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
            }
            
            # 添加患者基本信息
            if 'name' in patient_data and len(patient_data['name']) > 0:
                patient_record['name'] = patient_data['name'][0].get('text', '')
            if 'birthDate' in patient_data:
                patient_record['birthDate'] = patient_data['birthDate']
            if 'gender' in patient_data:
                patient_record['gender'] = patient_data['gender']
            
            filtered_patients.append(patient_record)
        except requests.exceptions.RequestException as e:
            print(f"Error retrieving patient {patient_id}: {e}")
            continue
    
    return filtered_patients

if __name__ == '__main__':
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu4"
    patient_data = get_data_from_fhir_database(fhir_api_base)
    if patient_data is None:
        print('FHIR服务连接异常')
    else:
        if len(patient_data) == 0:
            print('没有查到符合标准的患者')
        else:
            print(f'有{len(patient_data)}名患者符合标准')
            for patient in patient_data:
                print(f"患者ID: {patient['id']}, Paperless文档ID: {patient['pxid']}")