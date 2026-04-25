# -*- coding: utf-8 -*-
import requests, datetime  # 可以使用的外部包只有这2个
from typing import Dict, Optional

# ***** 这个函数一定要有  *****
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
    except KeyError:
        print(f"Paperless doc ID not found for patient {prid}")
        return None

def get_patients_with_right_heart_catheterization(fhir_service_base_url):
    """
    查询有右心导管检查史的患者
    """
    # 构建查询URL - 查找符合profile的Procedure资源
    procedure_url = f"{fhir_service_base_url}/Procedure?_profile=http://localhost:3456/api/terminology/Profile/cnwqk655-RightHeartCatheterizationProfile&_include=Procedure:subject"
    
    try:
        response = requests.get(procedure_url)
        response.raise_for_status()
        bundle = response.json()
        
        patients_dict = {}
        
        # 处理分页
        while bundle:
            if 'entry' in bundle:
                for entry in bundle['entry']:
                    resource = entry.get('resource', {})
                    
                    # 只处理Procedure资源
                    if resource.get('resourceType') == 'Procedure':
                        subject_ref = resource.get('subject', {}).get('reference', '')
                        if subject_ref.startswith('Patient/'):
                            patient_id = subject_ref.split('/')[1]
                            
                            # 只考虑状态为completed的Procedure
                            if resource.get('status') == 'completed':
                                if patient_id not in patients_dict:
                                    patients_dict[patient_id] = {
                                        'patient_id': patient_id,
                                        'procedures': []
                                    }
                                
                                patients_dict[patient_id]['procedures'].append({
                                    'id': resource.get('id'),
                                    'performed_date': resource.get('performedDateTime', '')
                                })
            
            # 检查是否有下一页
            next_link = None
            for link in bundle.get('link', []):
                if link.get('relation') == 'next':
                    next_link = link.get('url')
                    break
            
            if next_link:
                response = requests.get(next_link)
                response.raise_for_status()
                bundle = response.json()
            else:
                break
        
        # 转换为列表格式
        patients_list = []
        for patient_id, patient_data in patients_dict.items():
            pxid = get_paperless_doc_id(patient_id)
            if pxid:
                patients_list.append({
                    'patient_id': patient_id,
                    'pxid': pxid,
                    'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}",
                    'procedure_count': len(patient_data['procedures'])
                })
        
        return patients_list
        
    except requests.exceptions.RequestException as e:
        print(f"Error querying FHIR service: {e}")
        return []

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = {}):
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
    
    # 获取有右心导管检查史的患者
    patients_with_procedure = get_patients_with_right_heart_catheterization(fhir_service_base_url)
    
    return patients_with_procedure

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
            for patient in patient_data:
                print(f"患者ID: {patient['patient_id']}, Paperless ID: {patient['pxid']}, 右心导管检查次数: {patient['procedure_count']}")