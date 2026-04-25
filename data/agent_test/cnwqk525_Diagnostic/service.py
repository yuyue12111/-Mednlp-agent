# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个

def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    data = requests.get(url).json()
    return data['targetId']

def get_data_from_fhir_database(fhir_service_base_url):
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
    
    # 搜索符合食管癌术前诊断条件的Condition资源
    profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk525-esophageal-cancer-preop-diagnosis"
    search_url = f"{fhir_service_base_url}/Condition?_profile={profile_url}&_count=100"
    
    try:
        response = requests.get(search_url)
        if response.status_code != 200:
            print(f"Failed to search conditions: {response.status_code}")
            return None
            
        bundle = response.json()
        conditions = []
        
        # 处理分页
        while True:
            if 'entry' in bundle:
                for entry in bundle['entry']:
                    resource = entry.get('resource', {})
                    if resource.get('resourceType') == 'Condition':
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
        
        # 提取符合条件的患者ID
        patient_ids = set()
        for condition in conditions:
            subject = condition.get('subject', {})
            if 'reference' in subject and subject['reference'].startswith('Patient/'):
                patient_ids.add(subject['reference'])
        
        # 获取患者详细信息
        filtered_patients = []
        for patient_ref in patient_ids:
            patient_id = patient_ref.replace('Patient/', '')
            patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
            
            patient_response = requests.get(patient_url)
            if patient_response.status_code == 200:
                patient_data = patient_response.json()
                
                # 构建患者信息字典
                patient_info = {
                    'prid': patient_ref,
                    'name': '',
                    'gender': '',
                    'birthDate': '',
                    'pxid': get_paperless_doc_id(patient_id)
                }
                
                # 提取姓名
                if 'name' in patient_data:
                    for name in patient_data['name']:
                        if 'text' in name:
                            patient_info['name'] = name['text']
                            break
                        elif 'given' in name and 'family' in name:
                            given = ' '.join(name['given'])
                            family = name['family']
                            patient_info['name'] = f"{family} {given}"
                            break
                
                # 提取性别和出生日期
                if 'gender' in patient_data:
                    gender = patient_data['gender']
                    if gender == 'male':
                        patient_info['gender'] = '男'
                    elif gender == 'female':
                        patient_info['gender'] = '女'
                    else:
                        patient_info['gender'] = gender
                
                if 'birthDate' in patient_data:
                    patient_info['birthDate'] = patient_data['birthDate']
                
                # 添加详情URL
                patient_info['detailsUrl'] = f"/app/timeline/patient?rid={patient_ref}"
                
                filtered_patients.append(patient_info)
        
        return filtered_patients
        
    except Exception as e:
        print(f"Error during FHIR search: {str(e)}")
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