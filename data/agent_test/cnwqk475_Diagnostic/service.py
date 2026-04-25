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
    
    # 搜索符合Profile的Condition资源
    profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk475-SpinalChronicPainDiagnosis"
    condition_search_url = f"{fhir_service_base_url}/Condition?_profile={profile_url}"
    
    try:
        condition_response = requests.get(condition_search_url)
        if condition_response.status_code != 200:
            print(f"Failed to search conditions: {condition_response.status_code}")
            return None
            
        condition_bundle = condition_response.json()
        if not condition_bundle.get('entry'):
            print("No conditions found matching the profile")
            return []
            
    except requests.exceptions.RequestException as e:
        print(f"Error searching conditions: {str(e)}")
        return None
    
    # 处理符合条件的Condition资源
    valid_patient_ids = set()
    patient_conditions = {}
    
    for entry in condition_bundle.get('entry', []):
        condition = entry.get('resource', {})
        
        # 检查是否包含必需的扩展
        extensions = condition.get('extension', [])
        pain_cause_ext = None
        pain_duration_ext = None
        
        for ext in extensions:
            ext_url = ext.get('url', '')
            if ext_url == "http://localhost:3456/api/terminology/StructureDefinition/cnwqk475-pain-cause":
                pain_cause_ext = ext
            elif ext_url == "http://localhost:3456/api/terminology/StructureDefinition/cnwqk475-pain-duration":
                pain_duration_ext = ext
        
        # 验证扩展值是否符合标准
        if pain_cause_ext and pain_duration_ext:
            # 检查疼痛原因扩展
            cause_value = pain_cause_ext.get('valueCodeableConcept', {})
            cause_codings = cause_value.get('coding', [])
            cause_valid = any(
                coding.get('system') == "http://localhost:3456/api/terminology/CodeSystem/cnwqk475-CauseCS" 
                for coding in cause_codings
            )
            
            # 检查持续时间扩展
            duration_value = pain_duration_ext.get('valueCodeableConcept', {})
            duration_codings = duration_value.get('coding', [])
            duration_valid = any(
                coding.get('system') == "http://localhost:3456/api/terminology/CodeSystem/cnwqk475-DurationCS" and
                coding.get('code') == "more_than_3_months"
                for coding in duration_codings
            )
            
            # 如果两个扩展都有效，记录患者ID
            if cause_valid and duration_valid:
                patient_ref = condition.get('subject', {}).get('reference', '')
                if patient_ref.startswith('Patient/'):
                    patient_id = patient_ref.replace('Patient/', '')
                    valid_patient_ids.add(patient_id)
                    
                    # 记录患者的所有符合条件的Condition
                    if patient_id not in patient_conditions:
                        patient_conditions[patient_id] = []
                    patient_conditions[patient_id].append(condition)
    
    # 获取患者详细信息
    filtered_patients = []
    for patient_id in valid_patient_ids:
        patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
        try:
            patient_response = requests.get(patient_url)
            if patient_response.status_code == 200:
                patient_data = patient_response.json()
                
                # 获取患者基本信息
                name_parts = []
                for name in patient_data.get('name', []):
                    given_names = ' '.join(name.get('given', []))
                    family_name = name.get('family', '')
                    if given_names or family_name:
                        name_parts.append(f"{given_names} {family_name}".strip())
                
                patient_name = ', '.join(name_parts) if name_parts else '未知'
                
                # 获取性别
                gender = patient_data.get('gender', '未知')
                gender_display = {
                    'male': '男',
                    'female': '女',
                    'unknown': '未知',
                    'other': '其他'
                }.get(gender, '未知')
                
                # 获取出生日期
                birth_date = patient_data.get('birthDate', '未知')
                
                # 获取paperless文档ID
                try:
                    pxid = get_paperless_doc_id(patient_id)
                except:
                    pxid = "获取失败"
                
                # 获取最新的诊断日期
                latest_onset = None
                for condition in patient_conditions.get(patient_id, []):
                    onset_date = condition.get('onsetDateTime')
                    if onset_date and (not latest_onset or onset_date > latest_onset):
                        latest_onset = onset_date
                
                # 添加到结果列表
                filtered_patients.append({
                    'pid': patient_id,
                    'name': patient_name,
                    'gender': gender_display,
                    'birthDate': birth_date,
                    'latestDiagnosisDate': latest_onset,
                    'pxid': pxid,
                    'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
                })
                
        except requests.exceptions.RequestException as e:
            print(f"Error fetching patient {patient_id}: {str(e)}")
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