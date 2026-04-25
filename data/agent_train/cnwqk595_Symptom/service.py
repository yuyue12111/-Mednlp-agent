# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个
from typing import Dict, Optional

# ***** 这个函数一定要有  *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    data = requests.get(url).json()
    return data['targetId']

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = {}):
    """
    从FHIR数据库中查询符合GERD症状标准的患者
    
    参数:
    anchor_dates (Dict[str, str]): 包含不同时间参考的字典，格式为:
        {
            "主诉": "YYYY-MM-DD",  # 播种时间
        }
        至少需要提供一个时间参考
    """
    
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
    
    # 定义GERD症状编码
    gerd_symptoms = [
        "http://localhost:3456/api/terminology/CodeSystem/icd10|R12",  # 烧心
        "http://localhost:3456/api/terminology/CodeSystem/cnwqk595-gerd-symptoms-cs|heartburn",  # 烧心
        "http://localhost:3456/api/terminology/CodeSystem/cnwqk595-gerd-symptoms-cs|acid_regurgitation",  # 泛酸
        "http://localhost:3456/api/terminology/CodeSystem/cnwqk595-gerd-symptoms-cs|retrosternal_burning_pain",  # 胸骨后灼痛
        "http://localhost:3456/api/terminology/CodeSystem/cnwqk595-gerd-symptoms-cs|coughing_when_lying_down",  # 平卧或睡眠时呛咳
        "http://localhost:3456/api/terminology/CodeSystem/cnwqk595-gerd-symptoms-cs|throat_discomfort"  # 咽喉不适
    ]
    
    # 查询所有有GERD症状的Observation
    observations = []
    for symptom in gerd_symptoms:
        params = {
            'code': symptom,
            '_profile': 'http://localhost:3456/api/terminology/Profile/cnwqk595-gerd-symptoms-observation',
            '_count': 1000  # 获取尽可能多的结果
        }
        
        try:
            response = requests.get(fhir_service_base_url + '/Observation', params=params)
            if response.status_code == 200:
                bundle = response.json()
                if 'entry' in bundle:
                    observations.extend([entry['resource'] for entry in bundle['entry']])
        except requests.exceptions.RequestException as e:
            print(f"Error querying for symptom {symptom}: {str(e)}")
            continue
    
    # 过滤出valueBoolean为true的Observation（即症状存在）
    positive_observations = [
        obs for obs in observations 
        if 'valueBoolean' in obs and obs['valueBoolean'] is True
    ]
    
    # 提取患者ID
    patient_ids = set()
    for obs in positive_observations:
        if 'subject' in obs and 'reference' in obs['subject']:
            patient_ref = obs['subject']['reference']
            if patient_ref.startswith('Patient/'):
                patient_ids.add(patient_ref.split('/')[1])
    
    # 获取患者详细信息
    filtered_patients = []
    for patient_id in patient_ids:
        try:
            # 获取患者基本信息
            patient_response = requests.get(fhir_service_base_url + '/Patient/' + patient_id)
            if patient_response.status_code != 200:
                continue
                
            patient_data = patient_response.json()
            
            # 获取患者的所有GERD症状Observation
            patient_symptoms = [
                obs for obs in positive_observations 
                if 'subject' in obs and 'reference' in obs['subject'] 
                and obs['subject']['reference'] == f'Patient/{patient_id}'
            ]
            
            # 提取症状信息
            symptoms_info = []
            for obs in patient_symptoms:
                if 'code' in obs and 'coding' in obs['code']:
                    for coding in obs['code']['coding']:
                        if 'display' in coding:
                            symptoms_info.append(coding['display'])
            
            # 去重
            symptoms_info = list(set(symptoms_info))
            
            # 构建患者记录
            patient_record = {
                'id': patient_id,
                'pxid': get_paperless_doc_id(patient_id),
                'symptoms': symptoms_info,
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
            print(f"Error getting patient {patient_id}: {str(e)}")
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