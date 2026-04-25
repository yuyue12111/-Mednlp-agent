# -*- coding: utf-8 -*-
import requests
import datetime

def get_data_from_fhir_database(fhir_service_base_url):
    # 检查FHIR服务是否可用
    fhir_api_metadata = fhir_service_base_url + '/metadata'
    try:
        metadata_response = requests.get(fhir_api_metadata)
        if metadata_response.status_code != 200:
            print("FHIR服务未就绪，状态码:", metadata_response.status_code)
            return []
    except requests.exceptions.RequestException as e:
        print("连接FHIR服务失败:", str(e))
        return []
    
    # 查询符合肛门手术患者标准的Procedure资源
    surgery_patients = []
    next_url = f"{fhir_service_base_url}/Procedure?_profile=http://localhost:3456/api/terminology/Profile/cnwqk75-anus-surgery-patient"
    
    while next_url:
        print(next_url)
        try:
            response = requests.get(next_url)
            if response.status_code != 200:
                print(f"查询失败，状态码: {response.status_code}, URL: {next_url}")
                break
                
            bundle = response.json()
            
            # 处理当前页的结果
            for entry in bundle.get('entry', []):
                resource = entry.get('resource', {})
                if resource.get('resourceType') == 'Procedure':
                    # 提取患者参考
                    subject_ref = resource.get('subject', {}).get('reference', '')
                    if subject_ref.startswith('Patient/'):
                        patient_id = subject_ref.split('/')[-1]
                        
                        # 获取患者详细信息
                        patient_response = requests.get(f"{fhir_service_base_url}/Patient/{patient_id}")
                        if patient_response.status_code == 200:
                            patient_data = patient_response.json()
                            
                            # 构造结果记录
                            record = {
                                'patient_id': patient_id,
                                'patient_name': get_patient_name(patient_data),
                                'birth_date': patient_data.get('birthDate', ''),
                                'gender': patient_data.get('gender', ''),
                                'procedure_date': resource.get('performedDateTime', ''),
                                'procedure_code': get_procedure_code(resource),
                                'detailsUrl': f"/app/timeline/patient?rid=Patient/{patient_id}"
                            }
                            surgery_patients.append(record)
                        else:
                            print(f"获取患者信息失败: {patient_id}, 状态码: {patient_response.status_code}")
            
            # 检查是否有下一页
            next_link = next((link for link in bundle.get('link', []) 
                             if link.get('relation') == 'next'), None)
            next_url = next_link.get('url') if next_link else None
        
        except requests.exceptions.RequestException as e:
            print("查询过程中发生错误:", str(e))
            break
        except ValueError as e:
            print("JSON解析错误:", str(e))
            break
    
    return surgery_patients

def get_patient_name(patient_resource):
    """从Patient资源中提取患者姓名"""
    for name in patient_resource.get('name', []):
        given = ' '.join(name.get('given', []))
        family = name.get('family', '')
        return f"{family}{given}"
    return "未知"

def get_procedure_code(procedure_resource):
    """从Procedure资源中提取手术编码"""
    for coding in procedure_resource.get('code', {}).get('coding', []):
        system = coding.get('system', '')
        code = coding.get('code', '')
        if 'cnwqk75-anus-surgery-cs' in system:
            return code
    return "未知"

if __name__ == '__main__':
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu3"
    patient_data = get_data_from_fhir_database(fhir_api_base)
    
    if not patient_data:
        print('没有查到符合标准的患者')
    else:
        print(f'有{len(patient_data)}名患者符合肛门手术患者标准')
        for i, patient in enumerate(patient_data, 1):
            print(f"\n患者 {i}:")
            print(f"ID: {patient['patient_id']}")
            print(f"姓名: {patient['patient_name']}")
            print(f"出生日期: {patient['birth_date']}")
            print(f"性别: {patient['gender']}")
            print(f"手术日期: {patient['procedure_date']}")
            print(f"手术编码: {patient['procedure_code']}")
            print(f"详情URL: {patient['detailsUrl']}")

# 为了适配smolagents，定义final_answer函数
def final_answer():
    fhir_api_base = "http://localhost:3456/api/fhir/baseDstu3"
    return get_data_from_fhir_database(fhir_api_base)