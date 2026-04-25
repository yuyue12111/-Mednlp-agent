# -*- coding: utf-8 -*-
import requests, datetime
from typing import Dict, Optional

# ***** 这个函数一定要有  *****
def get_paperless_doc_id(prid):
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            return data.get('targetId', '')
    except Exception as e:
        print(f"Error getting paperless doc ID for patient {prid}: {str(e)}")
    return ''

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
    except requests.exceptions.RequestException as e:
        print(f"Failed to connect to FHIR service: {str(e)}")
        return None

    # 查询符合年龄条件的ResearchSubject资源
    research_subjects_url = fhir_service_base_url + '/ResearchSubject?_profile=http://localhost:3456/api/terminology/Profile/cnwqk885-researchsubject-agerange'
    research_subjects = []
    
    try:
        while research_subjects_url:
            response = requests.get(research_subjects_url)
            if response.status_code != 200:
                print(f"Failed to fetch ResearchSubject resources: {response.status_code}")
                break
                
            bundle = response.json()
            if 'entry' in bundle:
                for entry in bundle['entry']:
                    research_subject = entry['resource']
                    research_subjects.append(research_subject)
            
            # 检查分页
            research_subjects_url = None
            for link in bundle.get('link', []):
                if link.get('relation') == 'next':
                    research_subjects_url = link.get('url')
                    break
    except Exception as e:
        print(f"Error fetching ResearchSubject resources: {str(e)}")
        return None

    # 获取对应的Patient资源并计算年龄
    filtered_patients = []
    today = datetime.datetime.now().date()
    
    for research_subject in research_subjects:
        # 获取关联的Patient
        patient_reference = research_subject.get('individual', {}).get('reference')
        if not patient_reference or not patient_reference.startswith('Patient/'):
            continue
            
        patient_id = patient_reference.split('/')[1]
        patient_url = fhir_service_base_url + f'/Patient/{patient_id}'
        print(patient_url)
        
        try:
            response = requests.get(patient_url)
            if response.status_code != 200:
                continue
                
            patient = response.json()
            birth_date_str = patient.get('birthDate')
            if not birth_date_str:
                continue
                
            # 计算年龄
            try:
                birth_date = datetime.datetime.strptime(birth_date_str, '%Y-%m-%d').date()
                age = today.year - birth_date.year
                if today.month < birth_date.month or (today.month == birth_date.month and today.day < birth_date.day):
                    age -= 1
                    
                # 检查年龄是否在18-80之间
                if 18 <= age <= 80:

                    pxid = get_paperless_doc_id(patient_id)

                    #pxid = '23-1'
                    patient_data = {
                        'id': patient_id,
                        
                        'birthDate': birth_date_str,
                        'age': age,
                        'pxid': pxid,
                        'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
                    }
                    filtered_patients.append(patient_data)
                    
            except ValueError:
                continue
                
        except Exception as e:
            print(f"Error processing patient {patient_id}: {str(e)}")
            continue

    return filtered_patients

if __name__ == '__main__':
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu4"
    patient_data = get_data_from_fhir_database(fhir_api_base)
    if patient_data is None:
        print('执行过程中出现问题')
    else:
        if len(patient_data) == 0:
            print('没有查到符合标准的患者')
        else:
            print(f'有{len(patient_data)}名患者符合标准')