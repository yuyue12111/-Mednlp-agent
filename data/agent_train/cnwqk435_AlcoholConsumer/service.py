# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个
def get_paperless_doc_id( prid):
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
    
    # 查询所有符合Profile的Observation
    observation_url = f"{fhir_service_base_url}/Observation"
    profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk435-alcohol-consumption"
    
    params = {
        '_profile': profile_url,
        '_count': 1000  # 获取足够多的记录
    }
    
    try:
        response = requests.get(observation_url, params=params)
        if response.status_code != 200:
            print(f"Failed to fetch observations: {response.status_code}")
            return None
            
        observations = response.json().get('entry', [])
        print(f"Found {len(observations)} alcohol consumption observations")
        
        # 按患者分组并处理
        patient_observations = {}
        for entry in observations:
            obs = entry.get('resource', {})
            subject_ref = obs.get('subject', {}).get('reference', '')
            
            if subject_ref.startswith('Patient/'):
                patient_id = subject_ref.replace('Patient/', '')
                
                if patient_id not in patient_observations:
                    patient_observations[patient_id] = []
                
                patient_observations[patient_id].append(obs)
        
        # 筛选符合条件的患者
        filtered_patients = []
        for patient_id, obs_list in patient_observations.items():
            # 获取最新记录
            latest_obs = None
            latest_date = None
            
            for obs in obs_list:
                effective_date = obs.get('effectiveDateTime')
                if effective_date:
                    try:
                        obs_date = datetime.datetime.fromisoformat(effective_date.replace('Z', '+00:00'))
                        if latest_date is None or obs_date > latest_date:
                            latest_date = obs_date
                            latest_obs = obs
                    except:
                        continue
            
            if not latest_obs:
                continue
                
            # 检查是否符合标准
            if is_qualified_patient(latest_obs):
                # 获取患者基本信息
                patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
                patient_response = requests.get(patient_url)
                
                patient_info = {}
                if patient_response.status_code == 200:
                    patient_data = patient_response.json()
                    patient_info = {
                        'id': patient_id,
                        'pxid': get_paperless_doc_id(patient_data.get('id')),
                        'name': get_patient_name(patient_data),
                        'gender': patient_data.get('gender', 'unknown'),
                        'birthDate': patient_data.get('birthDate', ''),
                        'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
                    }
                
                # 添加饮酒信息
                alcohol_info = extract_alcohol_info(latest_obs)
                patient_info.update(alcohol_info)
                
                filtered_patients.append(patient_info)
        
        return filtered_patients
        
    except Exception as e:
        print(f"Error processing FHIR data: {str(e)}")
        return None

def is_qualified_patient(observation):
    """
    检查患者是否符合饮酒史标准
    标准: 无饮酒史 或 (有饮酒史且女性<10g/天，男性<20g/天)
    """
    # 提取饮酒史状态
    history_status = None
    daily_intake = None
    
    for component in observation.get('component', []):
        code = component.get('code', {}).get('coding', [{}])[0].get('code', '')
        
        if code == 'drinking-history-status':
            history_code = component.get('valueCodeableConcept', {}).get('coding', [{}])[0].get('code', '')
            history_status = history_code == 'no-history'  # True表示无饮酒史
            
        elif code == 'average-alcohol-intake':
            daily_intake = component.get('valueQuantity', {}).get('value')
    
    # 如果无饮酒史，直接符合标准
    if history_status is True:
        return True
    
    # 如果有饮酒史但摄入量未知，不符合标准
    if daily_intake is None:
        return False
    
    # 获取患者性别以确定摄入量标准
    patient_id = observation.get('subject', {}).get('reference', '').replace('Patient/', '')
    patient_url = f"http://localhost:3456/api/fhir/baseDstu3/Patient/{patient_id}"
    
    try:
        patient_response = requests.get(patient_url)
        if patient_response.status_code == 200:
            patient_data = patient_response.json()
            gender = patient_data.get('gender', 'unknown')
            
            # 根据性别判断摄入量标准
            if gender == 'female':
                return daily_intake < 10
            else:  # male or unknown
                return daily_intake < 20
    except:
        pass
    
    return False

def extract_alcohol_info(observation):
    """从Observation中提取饮酒信息"""
    result = {
        'alcoholHistory': 'unknown',
        'duration': None,
        'dailyIntake': None,
        'lastObservationDate': observation.get('effectiveDateTime', '')
    }
    
    for component in observation.get('component', []):
        code = component.get('code', {}).get('coding', [{}])[0].get('code', '')
        
        if code == 'drinking-history-status':
            history_code = component.get('valueCodeableConcept', {}).get('coding', [{}])[0].get('code', '')
            result['alcoholHistory'] = '无饮酒史' if history_code == 'no-history' else '有饮酒史'
            
        elif code == 'duration-of-drinking':
            result['duration'] = component.get('valueQuantity', {}).get('value')
            
        elif code == 'average-alcohol-intake':
            result['dailyIntake'] = component.get('valueQuantity', {}).get('value')
    
    return result

def get_patient_name(patient_data):
    """从患者数据中提取姓名"""
    names = patient_data.get('name', [])
    if names:
        name = names[0]
        given = ' '.join(name.get('given', []))
        family = name.get('family', '')
        return f"{family} {given}".strip()
    return "未知"

if __name__ == '__main__':
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu3"
    patient_data = get_data_from_fhir_database(fhir_api_base)
    if patient_data is None:
        print('something wrong during execution')
    else:
        if len(patient_data) == 0:
            print('没有查到符合标准的患者')
        else:
            print(f'有{len(patient_data)}患者符合标准')
            for patient in patient_data:
                print(f"患者ID: {patient['id']}, 姓名: {patient.get('name', '未知')}, "
                      f"饮酒史: {patient.get('alcoholHistory', '未知')}, "
                      f"日摄入量: {patient.get('dailyIntake', '未知')}g/天")