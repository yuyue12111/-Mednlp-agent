# -*- coding: utf-8 -*-
import requests
import datetime

def get_paperless_doc_id(prid):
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

    # Search for Procedure resources matching the profile
    profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk225-radiotherapy-procedure"
    search_url = f"{fhir_service_base_url}/Procedure?_profile={profile_url}"
    
    try:
        response = requests.get(search_url)
        if response.status_code != 200:
            print(f"Failed to search Procedures: {response.status_code}")
            return None
            
        bundle = response.json()
        if bundle.get('resourceType') != 'Bundle' or 'entry' not in bundle:
            print("No procedures found or invalid response")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"Error during FHIR search: {str(e)}")
        return None

    # Extract patient references from procedures
    patient_refs = set()
    for entry in bundle.get('entry', []):
        resource = entry.get('resource', {})
        subject_ref = resource.get('subject', {}).get('reference', '')
        if subject_ref.startswith('Patient/'):
            patient_id = subject_ref.split('/')[1]
            patient_refs.add(patient_id)

    # Get patient details and paperless IDs
    filtered_patients = []
    for patient_id in patient_refs:
        try:
            # Get patient resource to verify it exists
            patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
            patient_response = requests.get(patient_url)
            
            if patient_response.status_code == 200:
                patient_data = patient_response.json()
                pxid = get_paperless_doc_id(patient_id)
                
                patient_info = {
                    'id': patient_id,
                    'pxid': pxid,
                    'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
                }
                filtered_patients.append(patient_info)
                
        except requests.exceptions.RequestException as e:
            print(f"Error fetching patient {patient_id}: {str(e)}")
            continue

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
            print(f'有{len(patient_data)}患者符合标准')