# -*- coding: utf-8 -*-
import requests  # 可以使用的外部包只有这2个
import datetime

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

def get_data_from_fhir_database(fhir_service_base_url):
    # Check if FHIR service is ready
    fhir_api_metadata = fhir_service_base_url + '/metadata'
    try:
        metadata_response = requests.get(fhir_api_metadata)
        if metadata_response.status_code != 200:
            print("FHIR service is not ready")
            return None
    except requests.exceptions.RequestException as e:
        print(f"Failed to connect to FHIR service: {e}")
        return None

    # Define profile URL and value codes for search
    profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk495-PathologicalDiagnosisObservation"
    
    # Search for observations with the specific profile
    search_url = f"{fhir_service_base_url}/Observation?_profile={profile_url}&_count=100"
    
    try:
        response = requests.get(search_url)
        response.raise_for_status()
        bundle = response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error searching Observations: {e}")
        return None

    patient_ids = set()
    
    # Process bundle and collect patient IDs
    if bundle.get('resourceType') == 'Bundle' and 'entry' in bundle:
        for entry in bundle['entry']:
            resource = entry.get('resource', {})
            if resource.get('resourceType') == 'Observation':
                # Check if the observation has the required valueCodeableConcept
                value_codeable_concept = resource.get('valueCodeableConcept', {})
                codings = value_codeable_concept.get('coding', [])
                
                has_required_code = False
                for coding in codings:
                    system = coding.get('system', '')
                    code = coding.get('code', '')
                    if (system == "http://localhost:3456/api/terminology/CodeSystem/icd10" and code == "C83.3") or \
                       (system == "http://localhost:3456/api/terminology/CodeSystem/icdo3" and code == "9680/3"):
                        has_required_code = True
                        break
                
                # If the observation has the required code, add the patient ID
                if has_required_code:
                    subject = resource.get('subject', {})
                    if 'reference' in subject:
                        ref = subject['reference']
                        if ref.startswith('Patient/'):
                            patient_id = ref.split('/')[1]
                            patient_ids.add(patient_id)
    
    # If no patients found, return empty list
    if not patient_ids:
        return []
    
    # Get patient resources and add pxid
    filtered_patients = []
    for patient_id in patient_ids:
        pxid = get_paperless_doc_id(patient_id)
        if pxid:
            filtered_patients.append({
                'id': patient_id,
                'pxid': pxid,
                'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
            })
    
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
            print(f'有{len(patient_data)}名患者符合标准')