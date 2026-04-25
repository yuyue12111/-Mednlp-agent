# -*- coding: utf-8 -*-
import requests, datetime
from typing import Dict, Optional, List

def get_paperless_doc_id(prid):
    """Get paperless document ID from EMPI service"""
    url = f'http://127.0.0.1:3456/api/empi?source=FHIR_PATIENT&sourceId={prid}&target=PAPERLESS_NGX'
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        return data.get('targetId', '')
    except requests.exceptions.RequestException:
        print(f"Failed to get paperless doc ID for patient {prid}")
        return ''

def filter_resources_without_reference_date_system(fhir_service_base_url):
    """Filter ResearchSubject resources with the specified profile"""
    research_subjects = []
    next_url = f"{fhir_service_base_url}/ResearchSubject?_profile=http://localhost:3456/api/terminology/Profile/cnwqk915-ResearchSubjectProfile"
    
    while next_url:
        try:
            response = requests.get(next_url)
            response.raise_for_status()
            bundle = response.json()
            
            if 'entry' in bundle:
                for entry in bundle['entry']:
                    if 'resource' in entry and entry['resource']['resourceType'] == 'ResearchSubject':
                        research_subjects.append(entry['resource'])
            
            # Handle pagination
            next_link = next((link for link in bundle.get('link', []) if link.get('relation') == 'next'), None)
            next_url = next_link['url'] if next_link else None
                
        except requests.exceptions.RequestException:
            print("Failed to fetch ResearchSubject resources")
            break
    
    return research_subjects

def get_patient_details(patient_reference, fhir_service_base_url):
    """Get patient details from patient reference"""
    if not patient_reference.startswith('Patient/'):
        return None
    
    patient_id = patient_reference.replace('Patient/', '')
    url = f"{fhir_service_base_url}/Patient/{patient_id}"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException:
        print(f"Failed to fetch patient {patient_id}")
        return None

def get_data_from_fhir_database(fhir_service_base_url, anchor_dates: Optional[Dict[str, str]] = None):
    """Get patients that meet clinical research criteria"""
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

    # Get ResearchSubject resources with the specified profile
    research_subjects = filter_resources_without_reference_date_system(fhir_service_base_url)
    
    # Extract unique patient references
    patient_refs = set()
    for rs in research_subjects:
        if 'individual' in rs and 'reference' in rs['individual']:
            patient_refs.add(rs['individual']['reference'])
    
    # Get patient details and format results
    filtered_patients = []
    for patient_ref in patient_refs:
        patient_data = get_patient_details(patient_ref, fhir_service_base_url)
        if patient_data:
            patient_id = patient_data.get('id', '')
            
            # Create patient record
            patient_record = {
                'id': patient_id,
                'gender': patient_data.get('gender', 'unknown'),
                'birthDate': patient_data.get('birthDate', ''),
                'pxid': get_paperless_doc_id(patient_id),
                'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
            }
            
            filtered_patients.append(patient_record)
    
    return filtered_patients

if __name__ == '__main__':
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu4"
    patient_data = get_data_from_fhir_database(fhir_api_base)
    
    if patient_data is None:
        print('Something wrong during execution')
    else:
        if len(patient_data) == 0:
            print('没有查到符合标准的患者')
        else:
            print(f'有{len(patient_data)}位患者符合标准')