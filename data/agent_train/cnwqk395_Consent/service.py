# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个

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
    
    # 查询符合研究知情同意标准的Consent资源
    consent_search_url = f"{fhir_service_base_url}/Consent"
    consent_params = {
        "status": "active",
        "scope": "http://terminology.hl7.org/CodeSystem/consentscope|research",
        "_profile": "http://localhost:3456/api/terminology/Profile/cnwqk395-research-informed-consent"
    }
    
    try:
        consent_response = requests.get(consent_search_url, params=consent_params)
        if consent_response.status_code != 200:
            print(f"Failed to query Consent resources: {consent_response.status_code}")
            return None
            
        consent_bundle = consent_response.json()
        if not consent_bundle.get("entry"):
            print("No consent records found")
            return []
            
        # 提取患者ID并去重
        patient_ids = set()
        for entry in consent_bundle.get("entry", []):
            resource = entry.get("resource", {})
            patient_ref = resource.get("patient", {}).get("reference", "")
            if patient_ref.startswith("Patient/"):
                patient_id = patient_ref.split("/")[1]
                patient_ids.add(patient_id)
        
        # 获取患者详细信息
        filtered_patients = []
        for patient_id in patient_ids:
            patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
            patient_response = requests.get(patient_url)
            
            if patient_response.status_code == 200:
                patient_data = patient_response.json()
                
                # 提取患者基本信息
                patient_info = {
                    "id": patient_id,
                    "detailsUrl": f"/app/timeline/patient?rid=Patient/{patient_id}"
                }
                
                # 添加姓名
                names = patient_data.get("name", [])
                if names:
                    name_parts = []
                    given_names = names[0].get("given", [])
                    for given in given_names:
                        name_parts.append(given)
                    
                    family_name = names[0].get("family", "")
                    if family_name:
                        name_parts.append(family_name)
                    
                    patient_info["name"] = " ".join(name_parts)
                
                # 添加性别
                gender = patient_data.get("gender", "")
                if gender:
                    patient_info["gender"] = "男" if gender == "male" else "女" if gender == "female" else "未知"
                
                # 添加出生日期
                birth_date = patient_data.get("birthDate", "")
                if birth_date:
                    patient_info["birthDate"] = birth_date
                
                filtered_patients.append(patient_info)
        
        return filtered_patients
        
    except requests.exceptions.RequestException as e:
        print(f"Error querying FHIR service: {str(e)}")
        return None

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