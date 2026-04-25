import json
import base64
import pandas as pd

# with open('result.json','rb')as f:
#     data = json.load(f)
# entry = data['entry'][1:]


# for i in range(len(entry)):
#     tmp = entry[i]
#     if tmp['resource']['content'][0]['data']!=b"":
#         code = base64.b64decode(tmp['resource']['content'][0]['data'])
#         with open(f'code_{i}.py','w')as f:
#             f.write(code.decode())
#         # print(code)
#         # break


# df = pd.read_excel('../A/train.xlsx')
# import os
# for index, row in df.iterrows():
#     id = 'cnwqk'+str(row['profile_id'])
#     label = row['label'].replace(' ','')
#     question = row['question']
#     fhir_fsh = row['FHIR_FSH']
#     nlp_code = row['NLP_CODE']
#     service = row['FHIR_SERVICE_CODE']
#     dir_path = '../agent_train/'+id+'_'+label+'/'
#     if not os.path.exists(dir_path):
#         os.system('mkdir '+dir_path)
#     with open(dir_path+'question.txt','w')as f:
#         f.write(question)
#     with open(dir_path+'fhir_fsh.txt','w')as f:
#         f.write(fhir_fsh)
#     with open(dir_path+'nlp.py','w')as f:
#         f.write(nlp_code)
#     with open(dir_path+'service.py','w')as f:
#         f.write(service)

ids=[925,255,475,465,525,495]
ids=[905,915,625]
ids=[715,695,295]
ids=[765,585,225,205,85]
df = pd.read_excel('../B/test_B.xlsx')
import os
for index, row in df.iterrows():
    if row['profile_id'] not in ids:
        continue
    id = 'cnwqk'+str(row['profile_id'])
    label = row['label'].replace(' ','')
    question = row['question']
    fhir_fsh = row['FHIR_FSH']
    service = row['FHIR_SERVICE_CODE']
    dir_path = '../agent_test/'+id+'_'+label+'/'
    if not os.path.exists(dir_path):
        os.system('mkdir '+dir_path)
    with open(dir_path+'question.txt','w')as f:
        f.write(question)
    with open(dir_path+'fhir_fsh.txt','w')as f:
        f.write(fhir_fsh)
    with open(dir_path+'service.py','w')as f:
        f.write(service)