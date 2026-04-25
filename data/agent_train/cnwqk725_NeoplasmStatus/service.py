# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个
from typing import Dict, Optional, List

# ***** 这个函数一定要有  *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    try:
        response = requests.get(url)
        data = response.json()
        return data.get('targetId', '')
    except:
        return ''

def filter_resources_without_reference_date_system(fhir_service_base_url):
    """查询符合膀胱尿路上皮癌T2期及以上条件的患者"""
    # 构建查询URL，查找符合Profile的Condition资源
    profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk725-NeoplasmStatusProfile"
    search_url = f"{fhir_service_base_url}/Condition?_profile={profile_url}&_count=100"
    
    try:
        response = requests.get(search_url)
        if response.status_code != 200:
            print(f"FHIR查询失败: {response.status_code}")
            return []
            
        bundle = response.json()
        conditions = []
        
        # 处理分页
        while True:
            if 'entry' in bundle:
                for entry in bundle['entry']:
                    resource = entry.get('resource', {})
                    # 检查T分期是否符合T2及以上
                    if is_valid_t_stage(resource):
                        conditions.append(resource)
            
            # 检查是否有下一页
            next_link = None
            for link in bundle.get('link', []):
                if link.get('relation') == 'next':
                    next_link = link.get('url')
                    break
                    
            if not next_link:
                break
                
            response = requests.get(next_link)
            if response.status_code != 200:
                break
                
            bundle = response.json()
            
        return conditions
    except Exception as e:
        print(f"查询FHIR服务时出错: {str(e)}")
        return []

def is_valid_t_stage(condition_resource):
    """检查Condition资源是否符合T2期及以上的条件"""
    # 检查扩展中的T分期
    extensions = condition_resource.get('extension', [])
    for ext in extensions:
        if ext.get('url') == 'http://localhost:3456/api/terminology/Extension/cnwqk725-TStageExtension':
            value_codeable_concept = ext.get('valueCodeableConcept', {})
            codings = value_codeable_concept.get('coding', [])
            for coding in codings:
                if coding.get('system') == 'http://localhost:3456/api/terminology/CodeSystem/cnwqk725-TStageCS':
                    t_stage = coding.get('code', '')
                    # 检查是否为T2、T3或T4期
                    if t_stage in ['T2', 'T3', 'T4']:
                        return True
    return False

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

    # 获取符合条件的Condition资源
    conditions = filter_resources_without_reference_date_system(fhir_service_base_url)
    
    # 提取患者ID并去重
    patient_ids = set()
    for condition in conditions:
        subject = condition.get('subject', {})
        patient_ref = subject.get('reference', '')
        if patient_ref.startswith('Patient/'):
            patient_ids.add(patient_ref.split('/')[1])
    
    # 获取患者详细信息
    filtered_patients = []
    for patient_id in patient_ids:
        patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
        try:
            response = requests.get(patient_url)
            if response.status_code == 200:
                patient_data = response.json()
                
                # 获取患者基本信息
                patient_info = {
                    'id': patient_data.get('id'),
                    'name': get_patient_name(patient_data),
                    'birthDate': patient_data.get('birthDate', ''),
                    'gender': patient_data.get('gender', ''),
                    'pxid': get_paperless_doc_id(patient_id),
                    'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
                }
                filtered_patients.append(patient_info)
        except Exception as e:
            print(f"获取患者{patient_id}信息时出错: {str(e)}")
    
    return filtered_patients

def get_patient_name(patient_data):
    """从患者资源中提取姓名"""
    names = patient_data.get('name', [])
    if names:
        # 获取第一个名称
        name = names[0]
        given = ' '.join(name.get('given', []))
        family = name.get('family', '')
        return f"{family} {given}".strip()
    return ""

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
            for patient in patient_data:
                print(f"患者ID: {patient['id']}, 姓名: {patient['name']}, 出生日期: {patient['birthDate']}, 性别: {patient['gender']}")