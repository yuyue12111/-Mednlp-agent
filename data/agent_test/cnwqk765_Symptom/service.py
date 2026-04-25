# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个
from typing import Dict, Optional

# ***** 这个函数一定要有  *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    data = requests.get(url).json()
    return data['targetId']

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = None):
    if anchor_dates is None:
        anchor_dates = {}
    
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

    # 查询符合Profile的Condition资源
    profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk765-condition-history"
    search_url = f"{fhir_service_base_url}/Condition?_profile={profile_url}"
    
    try:
        response = requests.get(search_url)
        if response.status_code != 200:
            print(f"FHIR search failed with status code: {response.status_code}")
            return None
        
        bundle = response.json()
        if bundle.get("resourceType") != "Bundle" or "entry" not in bundle:
            print("No resources found or invalid bundle format")
            return None
        
        # 提取患者ID并去重
        patient_ids = set()
        for entry in bundle.get("entry", []):
            resource = entry.get("resource", {})
            subject_ref = resource.get("subject", {}).get("reference", "")
            if subject_ref.startswith("Patient/"):
                patient_id = subject_ref.split("/")[1]
                patient_ids.add(patient_id)
        
        # 构建患者列表
        filtered_patients = []
        for patient_id in patient_ids:
            # 获取患者详细信息
            patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
            patient_response = requests.get(patient_url)
            if patient_response.status_code == 200:
                patient_data = patient_response.json()
                pxid = get_paperless_doc_id(patient_id)
                
                patient_info = {
                    "id": patient_id,
                    "pxid": pxid,
                    "detailsUrl": f"/app/timeline/patient?rid=Patient/{patient_id}",
                    "name": patient_data.get("name", [{}])[0].get("text", ""),
                    "birthDate": patient_data.get("birthDate", ""),
                    "gender": patient_data.get("gender", "")
                }
                filtered_patients.append(patient_info)
        
        return filtered_patients
        
    except requests.exceptions.RequestException as e:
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