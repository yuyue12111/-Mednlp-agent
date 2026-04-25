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

    # Search for Procedure resources with the specific profile
    profile_url = "http://localhost:3456/api/terminology/Profile/cnwqk455-preoperative-chest-ct-with-contrast-profile"
    search_url = f"{fhir_service_base_url}/Procedure?_profile={profile_url}"
    
    try:
        response = requests.get(search_url)
        if response.status_code != 200:
            print(f"Failed to search Procedures: {response.status_code}")
            return None
        
        bundle = response.json()
        if bundle.get('resourceType') != 'Bundle' or 'entry' not in bundle:
            print("No Procedures found")
            return None
        
        # Collect unique patient IDs from matching Procedures
        patient_ids = set()
        for entry in bundle.get('entry', []):
            resource = entry.get('resource', {})
            
            # Verify the procedure meets all criteria
            if not _validate_procedure(resource):
                continue
                
            # Extract patient reference
            subject_ref = resource.get('subject', {}).get('reference', '')
            if subject_ref.startswith('Patient/'):
                patient_id = subject_ref.split('/')[1]
                patient_ids.add(patient_id)
        
        # Get patient details for each unique patient
        filtered_patients = []
        for patient_id in patient_ids:
            patient_url = f"{fhir_service_base_url}/Patient/{patient_id}"
            patient_response = requests.get(patient_url)
            
            if patient_response.status_code == 200:
                patient_data = patient_response.json()
                patient_dict = {
                    'id': patient_id,
                    'pxid': get_paperless_doc_id(patient_data.get('id')),
                    'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
                }
                
                # Add patient name if available
                if 'name' in patient_data:
                    names = []
                    for name in patient_data['name']:
                        if 'text' in name:
                            names.append(name['text'])
                        elif 'given' in name and 'family' in name:
                            names.append(' '.join(name['given'] + [name['family']]))
                    if names:
                        patient_dict['name'] = names[0]
                
                # Add patient gender if available
                if 'gender' in patient_data:
                    patient_dict['gender'] = patient_data['gender']
                
                # Add patient birth date if available
                if 'birthDate' in patient_data:
                    patient_dict['birthDate'] = patient_data['birthDate']
                
                filtered_patients.append(patient_dict)
        
        return filtered_patients
        
    except requests.exceptions.RequestException as e:
        print(f"Error accessing FHIR service: {str(e)}")
        return None

def _validate_procedure(procedure_resource):
    """Validate if a Procedure resource meets all criteria"""
    # Check code
    code_valid = False
    for coding in procedure_resource.get('code', {}).get('coding', []):
        if (coding.get('system') == 'http://localhost:3456/api/terminology/CodeSystem/cnwqk455-ct-procedure-codes' and
            coding.get('code') == 'chest-ct-with-contrast'):
            code_valid = True
            break
    
    # Check body site
    body_site_valid = False
    for body_site in procedure_resource.get('bodySite', []):
        for coding in body_site.get('coding', []):
            if (coding.get('system') == 'http://localhost:3456/api/terminology/CodeSystem/cnwqk455-body-sites' and
                coding.get('code') == 'chest'):
                body_site_valid = True
                break
        if body_site_valid:
            break
    
    # Check extensions
    contrast_used = False
    preoperative_indicator = False
    
    for extension in procedure_resource.get('extension', []):
        if (extension.get('url') == 'http://localhost:3456/api/terminology/StructureDefinition/cnwqk455-contrast-used' and
            extension.get('valueBoolean') is True):
            contrast_used = True
        elif (extension.get('url') == 'http://localhost:3456/api/terminology/StructureDefinition/cnwqk455-preoperative-indicator' and
              extension.get('valueBoolean') is True):
            preoperative_indicator = True
    
    return code_valid and body_site_valid and contrast_used and preoperative_indicator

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