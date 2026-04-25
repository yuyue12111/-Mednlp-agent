# -*- coding: utf-8 -*-
import requests
import datetime
from typing import Dict, Optional

# ***** 这个函数一定要有 *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        return data['targetId']
    except requests.exceptions.RequestException as e:
        print(f"Error getting paperless doc ID for patient {prid}: {e}")
        return None

def get_all_resources(base_url, params=None):
    """获取所有分页的资源"""
    resources = []
    url = base_url
    while url:
        try:
            response = requests.get(url, params=params)
            if response.status_code != 200:
                break
            bundle = response.json()
            if 'entry' in bundle:
                resources.extend([entry['resource'] for entry in bundle['entry']])
            url = None
            for link in bundle.get('link', []):
                if link.get('relation') == 'next':
                    url = link.get('url')
                    break
            params = None  # 后续页面URL已包含参数
        except requests.exceptions.RequestException as e:
            print(f"Error fetching resources from {url}: {e}")
            break
    return resources

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = {}):
    # Check if FHIR service is ready
    fhir_api_metadata = fhir_service_base_url + '/metadata'
    try:
        metadata_response = requests.get(fhir_api_metadata)
        if metadata_response.status_code != 200:
            print("FHIR service is not ready")
            return []
    except requests.exceptions.RequestException as e:
        print(f"Failed to connect to FHIR service: {e}")
        return []

    # 定义Profile URLs
    hemoglobin_profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk665-HemoglobinObservation"
    anc_profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk665-ANCObservation"
    plt_profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk665-PLTObservation"

    # 查询血红蛋白≥90 g/L的Observation
    hemoglobin_params = {
        '_profile': hemoglobin_profile_url,
        'value-quantity': 'ge90||g/L'
    }
    hemoglobin_observations = get_all_resources(fhir_service_base_url + '/Observation', hemoglobin_params)

    # 查询中性粒细胞绝对值≥1.5×10^9/L的Observation
    anc_params = {
        '_profile': anc_profile_url,
        'value-quantity': 'ge1.5||10^9/L'
    }
    anc_observations = get_all_resources(fhir_service_base_url + '/Observation', anc_params)

    # 查询血小板计数≥80×10^9/L的Observation
    plt_params = {
        '_profile': plt_profile_url,
        'value-quantity': 'ge80||10^9/L'
    }
    plt_observations = get_all_resources(fhir_service_base_url + '/Observation', plt_params)

    # 从Observation中提取患者ID
    def extract_patient_ids(observations):
        patient_ids = set()
        for obs in observations:
            subject_ref = obs.get('subject', {}).get('reference', '')
            if subject_ref.startswith('Patient/'):
                patient_id = subject_ref.split('/')[1]
                patient_ids.add(patient_id)
        return patient_ids

    hb_patient_ids = extract_patient_ids(hemoglobin_observations)
    anc_patient_ids = extract_patient_ids(anc_observations)
    plt_patient_ids = extract_patient_ids(plt_observations)

    # 找出同时满足三个条件的患者ID
    eligible_patient_ids = hb_patient_ids & anc_patient_ids & plt_patient_ids

    # 构建患者信息列表
    filtered_patients = []
    for patient_id in eligible_patient_ids:
        pxid = get_paperless_doc_id(patient_id)
        if pxid is not None:
            patient_data = {
                'id': patient_id,
                'pxid': pxid
            }
            filtered_patients.append(patient_data)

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