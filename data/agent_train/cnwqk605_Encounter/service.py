# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个
from typing import Dict, Optional

# ***** 这个函数一定要有  *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    data = requests.get(url).json()
    return data['targetId']

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = None):
    """
    接受包含不同锚点时间，用于计算，如果锚点时间为空，那么使用程序当前运行时间
    
    参数:
    anchor_dates (Dict[str, str]): 包含不同时间参考的字典，格式为:
        {
            "主诉": "YYYY-MM-DD",  # 播种时间
        }
        至少需要提供一个时间参考
    """
    if anchor_dates is None:
        anchor_dates = {}
    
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
    
    # 搜索符合Profile的Procedure，且类别为急诊
    procedure_params = {
        '_profile': 'http://localhost:3456/api/terminology/Profile/cnwqk605-procedure-profile',
        'category': 'http://localhost:3456/api/terminology/CodeSystem/cnwqk605-procedure-category-code-system|emergency',
        'code': 'http://localhost:3456/api/terminology/CodeSystem/cnwqk605-PCI-code-system|PCI',
        '_count': 100
    }
    
    try:
        procedure_response = requests.get(fhir_service_base_url + '/Procedure', params=procedure_params)
        if procedure_response.status_code != 200:
            print(f"Failed to search Procedure: {procedure_response.status_code}")
            return None
        
        procedure_bundle = procedure_response.json()
        patient_ids = set()
        
        # 提取所有符合条件的Procedure中的患者ID
        if 'entry' in procedure_bundle:
            for entry in procedure_bundle['entry']:
                resource = entry.get('resource', {})
                subject_ref = resource.get('subject', {}).get('reference', '')
                if subject_ref.startswith('Patient/'):
                    patient_ids.add(subject_ref.split('/')[1])
        
        # 获取患者详细信息
        filtered_patients = []
        for patient_id in patient_ids:
            patient_response = requests.get(f"{fhir_service_base_url}/Patient/{patient_id}")
            if patient_response.status_code == 200:
                patient_data = patient_response.json()
                
                # 构建患者信息字典
                patient_info = {
                    'rid': f"Patient/{patient_id}",
                    'id': patient_id,
                    'name': '',
                    'gender': patient_data.get('gender', 'unknown'),
                    'birthDate': patient_data.get('birthDate', ''),
                    'pxid': get_paperless_doc_id(patient_id),
                    'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
                }
                
                # 获取患者姓名
                if 'name' in patient_data and len(patient_data['name']) > 0:
                    name_obj = patient_data['name'][0]
                    if 'text' in name_obj:
                        patient_info['name'] = name_obj['text']
                    elif 'given' in name_obj and 'family' in name_obj:
                        given = name_obj['given'][0] if name_obj['given'] else ''
                        family = name_obj['family'] if name_obj['family'] else ''
                        patient_info['name'] = f"{family}{given}"
                
                filtered_patients.append(patient_info)
        
        return filtered_patients
        
    except Exception as e:
        print(f"Error during FHIR data retrieval: {str(e)}")
        return None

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