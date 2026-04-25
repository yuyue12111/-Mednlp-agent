import json
import base64
import uuid

def my_entry(id,text):
    tmp= {
      "resource": {
        "resourceType": "Library",
        "id": str(uuid.uuid1()),
        "name": id,
        "status": "active",
        "type": {
          "coding": [
            {
              "system": "http://terminology.hl7.org/CodeSystem/library-type",
              "code": "logic-library",
              "display": "Logic Library"
            }
          ]
        },
        "content": [
          {
            "contentType": "text/x-python",
            "data": text,
            "title": id
          }
        ]
      }
    }
    return tmp

with open('./test_B_message_bundle.json')as f:
    bundle = json.load(f)
import os
def traversal_folder(folder_path):
    global bundle
    for file_name in os.listdir(folder_path):
        file_path = os.path.join(folder_path, file_name)
        id = file_path.split('/')[-1].split('_')[0]
        # if id not in ["cnwqk925"]:
        #     continue
        with open(file_path+'/nlp.py','r')as f:
           code = f.read()
           code = base64.b64encode(code.encode()).decode()
        bundle['entry'].append(my_entry(id,code))
    bundle['total']=len(bundle['entry'])
# 调用函数
folder_path = r'../agent_test/'
traversal_folder(folder_path)
bundle['entry'][0]['resource']['id']=str(uuid.uuid1())
with open('./res.json','w')as f:
    json.dump(bundle,f,indent=4)

print('generate successfully! uuid='+bundle['entry'][0]['resource']['id'])