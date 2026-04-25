# -*- coding: utf-8 -*-
"""Batch candidate screening tests for the current backend."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "apps" / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app import create_app  # noqa: E402


BATCH_TEXT = """
P001 患者A
主诉：患者因呕血3小时急诊入院。
既往史：患者有高血压病史10年，否认糖尿病病史。
个人史：患者吸烟30年，每日吸烟20支。
诊断：肝硬化合并食管胃底静脉曲张破裂出血。
手术史：患者5年前因胆囊结石行腹腔镜胆囊切除术。

P002 患者B
主诉：在例行体检中发现肝脏存在包块。
现病史：患者无腹痛腹胀，无恶心呕吐。
既往史：患者有2型糖尿病病史5年。
个人史：患者不吸烟，也不饮酒。
诊断：肝脏占位性质待查，2型糖尿病。

P003 患者C
主诉：患者因间断性肉眼血尿1月余入院。
既往史：患者有长期饮酒史，每日饮白酒约100ml。
个人史：患者吸烟20年，每日吸烟10支。
诊断：膀胱肿瘤，肌层浸润性膀胱尿路上皮癌。
手术史：患者10年前曾行痔疮手术。无其他手术史。

P004 患者D
主诉：患者因胸闷胸痛2小时急诊入院。
既往史：患者有冠心病病史5年，4年前曾行冠状动脉支架植入术。
个人史：患者曾吸烟30年，戒烟5年。
治疗史：患者3年前因肺癌接受放疗治疗。
诊断：急性心肌梗死，冠心病。
"""


def main() -> None:
    app = create_app()
    with app.test_client() as client:
        preprocess = client.post("/api/batch-preprocess", json={"raw_batch_text": BATCH_TEXT})
        body = preprocess.get_json()
        print("Batch preprocess:", preprocess.status_code, body["success"], body["count"])

        for query in ["肛门手术患者", "不吸烟", "接受放疗的患者"]:
            response = client.post("/api/batch-screen-candidates", json={
                "clinical_query": query,
                "raw_batch_text": BATCH_TEXT,
                "mode": "template",
            })
            result = response.get_json()
            candidate_ids = [candidate["patient_id"] for candidate in result.get("candidates", [])]
            print("Query:", query)
            print("  status:", response.status_code, "success:", result.get("success"))
            print("  summary:", result.get("summary"))
            print("  candidates:", candidate_ids)


if __name__ == "__main__":
    main()
