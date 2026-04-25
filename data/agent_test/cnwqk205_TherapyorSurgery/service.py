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
    except requests.exceptions.RequestException as e:
        print(f"Failed to connect to FHIR service: {str(e)}")
        return None

    # Search for Procedure resources with status=planned (elective surgery)
    procedure_url = fhir_service_base_url + '/Procedure'
    try:
        procedure_response = requests.get(procedure_url)
        if procedure_response.status_code != 200:
            print(f"Failed to fetch Procedure resources: {procedure_response.status_code}")
            return None
            
        procedure_bundle = procedure_response.json()
        if 'entry' not in procedure_bundle:
            print("No Procedure resources found")
            return []
    except Exception as e:
        print(f"Error fetching Procedure resources: {str(e)}")
        return None

    filtered_patients = []
    patient_ids = set()  # To avoid duplicates

    # Define the required code systems and values
    thoracic_surgery_cs = "http://localhost:3456/api/terminology/CodeSystem/cnwqk205-thoracic-surgery-cs"
    anesthesia_method_cs = "http://localhost:3456/api/terminology/CodeSystem/cnwqk205-anesthesia-method-cs"
    anesthesia_depth_cs = "http://localhost:3456/api/terminology/CodeSystem/cnwqk205-anesthesia-depth-cs"
    
    thoracic_surgery_codes = ["pulmonary", "cardiac", "esophageal", "mediastinal", "chestwall"]
    required_anesthesia_method = "GA"
    required_anesthesia_depth = "GA"

    # Process each Procedure resource
    for entry in procedure_bundle.get('entry', []):
        procedure = entry.get('resource', {})
        
        # Check if it's a thoracic surgery
        code_valid = False
        for coding in procedure.get('code', {}).get('coding', []):
            if (coding.get('system') == thoracic_surgery_cs and 
                coding.get('code') in thoracic_surgery_codes):
                code_valid = True
                break
        if not code_valid:
            continue
            
        # Check anesthesia method extension
        anesthesia_method_valid = False
        for extension in procedure.get('extension', []):
            if (extension.get('url') == "http://localhost:3456/api/terminology/StructureDefinition/anesthesia-method"):
                for coding in extension.get('valueCodeableConcept', {}).get('coding', []):
                    if (coding.get('system') == anesthesia_method_cs and 
                        coding.get('code') == required_anesthesia_method):
                        anesthesia_method_valid = True
                        break
                if anesthesia_method_valid:
                    break
        if not anesthesia_method_valid:
            continue
            
        # Check anesthesia depth extension
        anesthesia_depth_valid = False
        for extension in procedure.get('extension', []):
            if (extension.get('url') == "http://localhost:3456/api/terminology/StructureDefinition/anesthesia-depth"):
                for coding in extension.get('valueCodeableConcept', {}).get('coding', []):
                    if (coding.get('system') == anesthesia_depth_cs and 
                        coding.get('code') == required_anesthesia_depth):
                        anesthesia_depth_valid = True
                        break
                if anesthesia_depth_valid:
                    break
        if not anesthesia_depth_valid:
            continue
            
        # Get patient reference
        subject_ref = procedure.get('subject', {}).get('reference', '')
        if not subject_ref.startswith('Patient/'):
            continue
            
        patient_id = subject_ref.split('/')[1]
        if patient_id in patient_ids:
            continue  # Skip duplicate patients
            
        # Fetch patient details
        patient_url = fhir_service_base_url + '/Patient/' + patient_id
        try:
            patient_response = requests.get(patient_url)
            if patient_response.status_code != 200:
                continue
                
            patient_resource = patient_response.json()
            patient_ids.add(patient_id)
            
            # Extract patient information
            patient_name = "Unknown"
            for name in patient_resource.get('name', []):
                if 'text' in name:
                    patient_name = name['text']
                    break
                elif 'given' in name and 'family' in name:
                    patient_name = f"{name['family'][0]} {''.join(name['given'])}"
                    break
                    
            # Create patient record
            patient_record = {
                'id': patient_id,
                'pxid': get_paperless_doc_id(patient_id), 
                'name': patient_name,
                'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
            }
            filtered_patients.append(patient_record)
            
        except Exception as e:
            print(f"Error fetching Patient {patient_id}: {str(e)}")
            continue

    return filtered_patients

if __name__ == '__main__':
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu3"
    patient_data = get_data_from_fhir_database(fhir_api_base)
    if patient_data is None:
        print('Something wrong during execution')
    else:
        if len(patient_data) == 0:
            print('没有查到符合标准的患者')
        else:
            print(f'有{len(patient_data)}名患者符合标准')