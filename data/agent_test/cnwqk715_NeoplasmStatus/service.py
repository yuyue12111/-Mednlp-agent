# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个
from typing import Dict, Optional

# ***** 这个函数一定要有  *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    try:
        data = requests.get(url).json()
        return data['targetId']
    except:
        return None

def filter_resources_without_reference_date_system(fhir_service_base_url):
    # 查询符合Profile的Observation资源
    profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk715-NeoplasmStatus"
    search_url = f"{fhir_service_base_url}/Observation?_profile={profile_url}"
    
    try:
        response = requests.get(search_url)
        if response.status_code != 200:
            return []
        
        bundle = response.json()
        observations = []
        
        # 处理分页
        while bundle:
            if 'entry' in bundle:
                for entry in bundle['entry']:
                    resource = entry.get('resource', {})
                    # 检查是否符合肿瘤侵及状态条件
                    if (resource.get('resourceType') == 'Observation' and
                        'component' in resource):
                        
                        # 检查下腔静脉和门静脉是否都未侵及
                        inferior_vena_cava_infiltrated = None
                        portal_vein_infiltrated = None
                        
                        for component in resource['component']:
                            code = component.get('code', {})
                            coding = code.get('coding', [{}])[0]
                            system = coding.get('system', '')
                            code_value = coding.get('code', '')
                            
                            if (system == "http://localhost:3456/api/terminology/CodeSystem/cnwqk715-InfiltrationSiteCS" and
                                code_value == "inferior_vena_cava"):
                                value_coding = component.get('valueCodeableConcept', {}).get('coding', [{}])[0]
                                if value_coding.get('code') == 'no':
                                    inferior_vena_cava_infiltrated = False
                                elif value_coding.get('code') == 'yes':
                                    inferior_vena_cava_infiltrated = True
                            
                            elif (system == "http://localhost:3456/api/terminology/CodeSystem/cnwqk715-InfiltrationSiteCS" and
                                  code_value == "portal_vein"):
                                value_coding = component.get('valueCodeableConcept', {}).get('coding', [{}])[0]
                                if value_coding.get('code') == 'no':
                                    portal_vein_infiltrated = False
                                elif value_coding.get('code') == 'yes':
                                    portal_vein_infiltrated = True
                        
                        # 如果两个血管都未侵及，则保留该Observation
                        if inferior_vena_cava_infiltrated is False and portal_vein_infiltrated is False:
                            observations.append(resource)
            
            # 检查是否有下一页
            next_link = None
            for link in bundle.get('link', []):
                if link.get('relation') == 'next':
                    next_link = link.get('url')
                    break
            
            if next_link:
                response = requests.get(next_link)
                if response.status_code == 200:
                    bundle = response.json()
                else:
                    bundle = None
            else:
                bundle = None
        
        return observations
    
    except requests.exceptions.RequestException:
        return []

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

    patients_dict = {}
    ct_criterion = {
        "id": "s611",
        "label": "Neoplasm Status",
        "text_Chinese": " 3. 病变未侵及下腔静脉、门静脉；",
        "text_English": " 3. The inferior vena cava and portal vein were not infiltrated; "
    }
    
    # 检查是否有anchor_topics
    if 'anchor_topics' not in ct_criterion:
        resources_b = filter_resources_without_reference_date_system(fhir_service_base_url)
        
        # 处理符合条件的Observation，获取患者信息
        for observation in resources_b:
            subject_ref = observation.get('subject', {}).get('reference', '')
            if subject_ref.startswith('Patient/'):
                patient_id = subject_ref.split('/')[1]
                
                # 获取患者详细信息
                patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
                patient_response = requests.get(patient_url)
                if patient_response.status_code == 200:
                    patient_data = patient_response.json()
                    
                    # 如果患者尚未在字典中，添加患者信息
                    if patient_id not in patients_dict:
                        patients_dict[patient_id] = {
                            'id': patient_id,
                            'resourceType': 'Patient',
                            'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}",
                            'pxid': get_paperless_doc_id(patient_id),
                            'observations': []
                        }
                    
                    # 添加Observation信息
                    patients_dict[patient_id]['observations'].append({
                        'id': observation.get('id'),
                        'effectiveDateTime': observation.get('effectiveDateTime', ''),
                        'components': observation.get('component', [])
                    })
    
    # 转换为列表并返回
    filtered_patients = list(patients_dict.values())
    
    # 为每个患者添加简明信息
    for patient in filtered_patients:
        # 提取基本信息
        name = ''
        if 'name' in patient:
            for n in patient['name']:
                if 'given' in n and 'family' in n:
                    name = f"{n['family'][0]}{n['given'][0]}"
                    break
        
        gender = patient.get('gender', 'unknown')
        birth_date = patient.get('birthDate', '')
        
        # 添加显示信息
        patient['display'] = f"患者{name} ({gender}, {birth_date})"
    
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
            print(f'有{len(patient_data)}名患者符合标准')