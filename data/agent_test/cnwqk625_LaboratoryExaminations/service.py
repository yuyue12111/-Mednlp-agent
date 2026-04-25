# -*- coding: utf-8 -*-
import requests, datetime
from typing import Dict, Optional, List

# 时间格式样例
# 2023-05-26T22:36:00Z
FHIR_DATE_TIME_PATTERN = '%Y-%m-%dT%H:%M:%SZ'

# ***** 这个函数一定要有 *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    try:
        data = requests.get(url).json()
        return data.get('targetId', '')
    except:
        return ''

def filter_resources_without_reference_date_system(fhir_service_base_url):
    """获取所有符合肝功能测试Profile的Observation资源"""
    observations = []
    url = f"{fhir_service_base_url}/Observation?_profile=http://localhost:3456/api/terminology/Profile/cnwqk625-liver-function-tests"
    
    while url:
        try:
            response = requests.get(url)
            if response.status_code != 200:
                break
                
            bundle = response.json()
            if 'entry' in bundle:
                observations.extend([entry['resource'] for entry in bundle['entry'] if 'resource' in entry])
            
            # 检查是否有下一页
            next_links = [link for link in bundle.get('link', []) if link.get('relation') == 'next']
            url = next_links[0]['url'] if next_links else None
        except:
            break
    
    return observations

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = {}):
    # Check if FHIR service is ready
    fhir_api_metadata = fhir_service_base_url + '/metadata'
    try:
        metadata_response = requests.get(fhir_api_metadata)
        if metadata_response.status_code != 200:
            print("FHIR service is not ready")
            return []
    except requests.exceptions.RequestException:
        print("Failed to connect to FHIR service")
        return []

    # 临床研究标准
    ct_criterion = {
        "id": "s1876",
        "label": "Laboratory Examinations",
        "text_Chinese": "某次就医期间总胆红素在正常范围上限1.5倍以内，丙氨酸氨基转移酶（ALT）和天冬氨酸氨基转移酶（AST）在正常范围上限3倍以内的患者。",
        "text_English": "Adequate liver function, as evidenced by a serum bilirubin taken during the certain adminitration <=1.5 times of the upper limit of the normal range, ALT and AST <=3 times of the upper limit of the normal range;",
        "comments": "modified|为了测评的可执行性，去掉了时间的限制：筛选期间->某次就医期间"
    }
    
    # 获取所有肝功能测试Observation
    observations = filter_resources_without_reference_date_system(fhir_service_base_url)
    
    # 按患者分组观察结果
    patient_observations = {}
    for obs in observations:
        patient_ref = obs.get('subject', {}).get('reference', '')
        if not patient_ref.startswith('Patient/'):
            continue
            
        patient_id = patient_ref.replace('Patient/', '')
        if patient_id not in patient_observations:
            patient_observations[patient_id] = []
        patient_observations[patient_id].append(obs)
    
    # 筛选符合条件的患者
    eligible_patients = []
    
    for patient_id, obs_list in patient_observations.items():
        # 检查每个观察结果是否满足条件
        meets_criteria = False
        
        for obs in obs_list:
            code = obs.get('code', {}).get('coding', [{}])[0].get('code', '')
            value = obs.get('valueQuantity', {}).get('value')
            
            # 获取参考范围上限
            upper_limit = None
            for ref_range in obs.get('referenceRange', []):
                if (ref_range.get('type', {}).get('coding', [{}])[0].get('code') == 'normal' and 
                    'high' in ref_range):
                    upper_limit = ref_range['high'].get('value')
                    break
            
            if not all([code, value, upper_limit]):
                continue
                
            # 检查是否满足条件
            if code == 'total_bilirubin' and value <= 1.5 * upper_limit:
                meets_criteria = True
            elif code in ['alt', 'ast'] and value <= 3 * upper_limit:
                meets_criteria = True
            else:
                meets_criteria = False
                break
        
        if meets_criteria:
            # 获取患者详细信息
            try:
                patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
                patient_response = requests.get(patient_url)
                if patient_response.status_code == 200:
                    patient_data = patient_response.json()
                    
                    # 提取患者基本信息
                    names = patient_data.get('name', [{}])
                    given_name = ' '.join(names[0].get('given', [])) if names else ''
                    family_name = names[0].get('family', '') if names else ''
                    
                    birth_date = patient_data.get('birthDate', '')
                    gender = patient_data.get('gender', '')
                    
                    # 获取标识符
                    identifier = ''
                    for id_obj in patient_data.get('identifier', []):
                        if id_obj.get('system') == 'http://hl7.org/fhir/sid/us-ssn':
                            identifier = id_obj.get('value', '')
                            break
                    
                    # 添加到符合条件的患者列表
                    eligible_patients.append({
                        'prid': patient_id,
                        'name': f"{family_name} {given_name}".strip(),
                        'birthDate': birth_date,
                        'gender': gender,
                        'identifier': identifier,
                        'pxid': get_paperless_doc_id(patient_id),
                        'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
                    })
            except:
                continue
    
    return eligible_patients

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