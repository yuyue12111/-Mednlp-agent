# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个

def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        return data.get('targetId', '')
    except requests.exceptions.RequestException as e:
        print(f"Error getting paperless doc ID for patient {prid}: {str(e)}")
        return ''

def get_data_from_fhir_database(fhir_service_base_url):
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
    
    # 查询肝硬化患者
    cirrhosis_url = f"{fhir_service_base_url}/Condition"
    cirrhosis_params = {
        "_profile": "http://localhost:3456/api/terminology/Profile/cnwqk545-LiverCirrhosisConditionProfile",
        "_count": 100
    }
    
    try:
        cirrhosis_response = requests.get(cirrhosis_url, params=cirrhosis_params)
        cirrhosis_response.raise_for_status()
        cirrhosis_data = cirrhosis_response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error querying cirrhosis conditions: {str(e)}")
        return None
    
    # 查询食管胃底静脉曲张破裂出血患者
    bleeding_url = f"{fhir_service_base_url}/Condition"
    bleeding_params = {
        "_profile": "http://localhost:3456/api/terminology/Profile/cnwqk545-EsophagogastricVaricealBleedingConditionProfile",
        "_count": 100
    }
    
    try:
        bleeding_response = requests.get(bleeding_url, params=bleeding_params)
        bleeding_response.raise_for_status()
        bleeding_data = bleeding_response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error querying bleeding conditions: {str(e)}")
        return None
    
    # 提取患者ID
    cirrhosis_patients = set()
    if 'entry' in cirrhosis_data:
        for entry in cirrhosis_data['entry']:
            resource = entry.get('resource', {})
            subject = resource.get('subject', {})
            if 'reference' in subject:
                patient_ref = subject['reference']
                if patient_ref.startswith('Patient/'):
                    patient_id = patient_ref.split('/')[1]
                    cirrhosis_patients.add(patient_id)
    
    bleeding_patients = set()
    if 'entry' in bleeding_data:
        for entry in bleeding_data['entry']:
            resource = entry.get('resource', {})
            subject = resource.get('subject', {})
            if 'reference' in subject:
                patient_ref = subject['reference']
                if patient_ref.startswith('Patient/'):
                    patient_id = patient_ref.split('/')[1]
                    bleeding_patients.add(patient_id)
    
    # 找出同时患有两种疾病的患者
    eligible_patients = cirrhosis_patients.intersection(bleeding_patients)
    
    # 获取患者详细信息
    filtered_patients = []
    for patient_id in eligible_patients:
        patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
        try:
            patient_response = requests.get(patient_url)
            patient_response.raise_for_status()
            patient_data = patient_response.json()
            
            # 提取患者基本信息
            patient_info = {
                'prid': patient_id,
                'name': '',
                'gender': '',
                'birthDate': '',
                'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}",
                'pxid': get_paperless_doc_id(patient_id)
            }
            
            # 处理姓名
            if 'name' in patient_data:
                names = patient_data['name']
                if names and len(names) > 0:
                    name_parts = []
                    if 'family' in names[0]:
                        name_parts.append(names[0]['family'])
                    if 'given' in names[0]:
                        name_parts.extend(names[0]['given'])
                    patient_info['name'] = ' '.join(name_parts)
            
            # 处理性别
            if 'gender' in patient_data:
                patient_info['gender'] = patient_data['gender']
            
            # 处理出生日期
            if 'birthDate' in patient_data:
                patient_info['birthDate'] = patient_data['birthDate']
            
            filtered_patients.append(patient_info)
            
        except requests.exceptions.RequestException as e:
            print(f"Error getting patient details for {patient_id}: {str(e)}")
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