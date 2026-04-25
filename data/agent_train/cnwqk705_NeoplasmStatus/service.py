# -*- coding: utf-8 -*-
import requests, datetime
from typing import Dict, Optional, List

# ***** 这个函数一定要有 *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        return data.get('targetId', '')
    except Exception as e:
        print(f"Error getting paperless doc ID for patient {prid}: {str(e)}")
        return ''

def get_observations_with_tumor_diameter(fhir_service_base_url):
    """获取所有肿瘤直径观测记录"""
    observations = []
    url = f"{fhir_service_base_url}/Observation"
    params = {
        "_profile": "http://localhost:3456/api/terminology/Profile/cnwqk705-TumorDiameterProfile",
        "_count": 100
    }
    
    try:
        while url:
            response = requests.get(url, params=params)
            response.raise_for_status()
            bundle = response.json()
            
            if bundle.get("entry"):
                observations.extend([entry["resource"] for entry in bundle["entry"] if entry.get("resource")])
            
            # 检查是否有下一页
            next_link = next((link["url"] for link in bundle.get("link", []) if link.get("relation") == "next"), None)
            url = next_link
            params = {}  # 后续请求URL已包含所有参数
            
    except Exception as e:
        print(f"Error fetching observations: {str(e)}")
    
    return observations

def filter_patients_by_tumor_size(observations):
    """根据肿瘤直径≥5cm筛选患者"""
    eligible_patients = {}
    
    for obs in observations:
        # 检查观测状态是否为final
        if obs.get("status") != "final":
            continue
            
        # 检查代码是否符合肿瘤直径
        code_valid = False
        for coding in obs.get("code", {}).get("coding", []):
            if (coding.get("system") == "http://localhost:3456/api/terminology/CodeSystem/cnwqk705-TumorDiameterCodeCS" and
                coding.get("code") == "tumor-diameter"):
                code_valid = True
                break
                
        if not code_valid:
            continue
            
        # 检查值是否符合≥5cm
        value_quantity = obs.get("valueQuantity", {})
        if (value_quantity.get("code") == "cm" and 
            value_quantity.get("system") == "http://unitsofmeasure.org" and
            value_quantity.get("value") is not None and
            float(value_quantity.get("value")) >= 5):
            
            # 提取患者ID
            patient_ref = obs.get("subject", {}).get("reference", "")
            if patient_ref.startswith("Patient/"):
                patient_id = patient_ref.split("/")[1]
                
                # 只保留每个患者的最新记录
                obs_date = obs.get("effectiveDateTime", "")
                if patient_id not in eligible_patients or obs_date > eligible_patients[patient_id].get("effectiveDateTime", ""):
                    eligible_patients[patient_id] = {
                        "patient_id": patient_id,
                        "observation_id": obs.get("id"),
                        "effectiveDateTime": obs_date,
                        "value": value_quantity.get("value"),
                        "unit": value_quantity.get("code")
                    }
    
    return eligible_patients

def get_patient_details(fhir_service_base_url, patient_ids):
    """获取患者详细信息"""
    patients_details = {}
    
    for patient_id in patient_ids:
        url = f"{fhir_service_base_url}/Patient/{patient_id}"
        try:
            response = requests.get(url)
            response.raise_for_status()
            patient_data = response.json()
            
            patients_details[patient_id] = {
                "id": patient_id,
                "gender": patient_data.get("gender", ""),
                "birthDate": patient_data.get("birthDate", ""),
                "name": "",
                "pxid": get_paperless_doc_id(patient_id)
            }
            
            # 提取患者姓名
            if patient_data.get("name"):
                name = patient_data["name"][0]
                name_parts = []
                if name.get("given"):
                    name_parts.extend(name["given"])
                if name.get("family"):
                    name_parts.append(name["family"])
                patients_details[patient_id]["name"] = " ".join(name_parts)
                
        except Exception as e:
            print(f"Error fetching patient {patient_id}: {str(e)}")
    
    return patients_details

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = None):
    # Check if FHIR service is ready
    fhir_api_metadata = fhir_service_base_url + '/metadata'
    try:
        metadata_response = requests.get(fhir_api_metadata)
        if metadata_response.status_code != 200:
            print("FHIR service is not ready")
            return []
    except requests.exceptions.RequestException as e:
        print(f"Failed to connect to FHIR service: {str(e)}")
        return []

    # 获取所有符合条件的观测记录
    observations = get_observations_with_tumor_diameter(fhir_service_base_url)
    
    # 筛选肿瘤直径≥5cm的患者
    eligible_patients = filter_patients_by_tumor_size(observations)
    
    # 获取患者详细信息
    patient_ids = list(eligible_patients.keys())
    patients_details = get_patient_details(fhir_service_base_url, patient_ids)
    
    # 合并数据
    result = []
    for patient_id, obs_info in eligible_patients.items():
        if patient_id in patients_details:
            patient_data = patients_details[patient_id]
            result.append({
                "id": patient_id,
                "name": patient_data["name"],
                "gender": patient_data["gender"],
                "birthDate": patient_data["birthDate"],
                "observation_id": obs_info["observation_id"],
                "effectiveDateTime": obs_info["effectiveDateTime"],
                "value": obs_info["value"],
                "unit": obs_info["unit"],
                "pxid": patient_data["pxid"],
                "detailsUrl": f"/app/timeline/patient?rid=Patient/{patient_id}"
            })
    
    return result

if __name__ == '__main__':
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu4"
    patient_data = get_data_from_fhir_database(fhir_api_base)
    if patient_data is None:
        print('执行过程中出现错误')
    else:
        if len(patient_data) == 0:
            print('没有查到符合标准的患者')
        else:
            print(f'有{len(patient_data)}名患者符合标准')
            for patient in patient_data:
                print(f"患者ID: {patient['id']}, 姓名: {patient['name']}, 肿瘤直径: {patient['value']}{patient['unit']}")