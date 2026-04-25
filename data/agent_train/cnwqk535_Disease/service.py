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
    
    # 查询符合精神疾病条件的患者
    # 使用_profile参数查找符合特定profile的Condition资源
    condition_url = f"{fhir_service_base_url}/Condition?_profile=http://localhost:3456/api/terminology/Profile/cnwqk535-mental-illness-condition-profile"
    
    try:
        condition_response = requests.get(condition_url)
        if condition_response.status_code != 200:
            print(f"Failed to query conditions: {condition_response.status_code}")
            return None
        
        conditions = condition_response.json().get('entry', [])
        
        # 提取患者ID并去重
        patient_ids = set()
        for condition in conditions:
            resource = condition.get('resource', {})
            subject_ref = resource.get('subject', {}).get('reference', '')
            if subject_ref.startswith('Patient/'):
                patient_ids.add(subject_ref.split('/')[1])
        
        # 获取患者详细信息
        filtered_patients = []
        for patient_id in patient_ids:
            patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
            patient_response = requests.get(patient_url)
            
            if patient_response.status_code == 200:
                patient_data = patient_response.json()
                
                # 提取患者基本信息
                patient_info = {
                    'prid': f"Patient/{patient_id}",
                    'name': '',
                    'gender': '',
                    'birthDate': '',
                    'pxid': get_paperless_doc_id(patient_id),
                    'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
                }
                
                # 处理姓名
                name_list = patient_data.get('name', [])
                if name_list and len(name_list) > 0:
                    name = name_list[0]
                    given = ' '.join(name.get('given', []))
                    family = name.get('family', '')
                    patient_info['name'] = f"{family}{given}"
                
                # 处理性别
                gender = patient_data.get('gender', '')
                if gender:
                    patient_info['gender'] = '男' if gender == 'male' else '女' if gender == 'female' else '未知'
                
                # 处理出生日期
                birth_date = patient_data.get('birthDate', '')
                if birth_date:
                    patient_info['birthDate'] = birth_date
                
                filtered_patients.append(patient_info)
        
        return filtered_patients
        
    except requests.exceptions.RequestException as e:
        print(f"Error querying FHIR database: {e}")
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