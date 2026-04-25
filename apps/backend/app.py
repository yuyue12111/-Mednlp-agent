# -*- coding: utf-8 -*-
"""Main Flask application for the medical NLP backend."""

from datetime import datetime
from pathlib import Path
import uuid

from flask import Flask, jsonify, request
from flask_cors import CORS

from agent_config import load_agent_config
from agent_generator import AgentCodeGenerator
from code_executor import CodeExecutor
from code_generator import CodeGenerator
from query_parser import NLPProcessor
from sample_queries import SAMPLE_CLINICAL_TEXT, SAMPLE_QUERIES, SHORT_CLINICAL_TEXT
from test_data import ALL_PATIENTS
from text_preprocessor import TextPreprocessor


def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app)

    project_root = Path(__file__).resolve().parents[2]
    agent_config = load_agent_config()
    preprocessor = TextPreprocessor()
    nlp_processor = NLPProcessor()
    code_generator = CodeGenerator()
    code_executor = CodeExecutor()
    agent_generator = AgentCodeGenerator(project_root, agent_config, code_executor)

    @app.route("/")
    def index():
        return jsonify({
            "status": "running",
            "service": "医学NLP代码自动生成Agent后端 - 增强版",
            "version": "4.1.0",
            "endpoints": {
                "/api/health": "健康检查",
                "/api/generate-code": "生成NLP代码",
                "/api/agent-generate-and-run": "Agent生成并执行代码",
                "/api/execute-code": "执行代码",
                "/api/preprocess": "预处理非结构化文本",
                "/api/test-examples": "测试示例",
                "/api/patients": "患者数据",
            },
        })

    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify({
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "service": "medical-nlp-agent-v4",
            "agent": {
                "model": agent_config.model,
                "base_url": agent_config.base_url,
                "has_api_key": agent_config.has_api_key,
                "max_repair_rounds": agent_config.max_repair_rounds,
            },
        })

    @app.route("/api/preprocess", methods=["POST"])
    def preprocess_text():
        try:
            data = request.get_json() or {}
            text = data.get("text", "").strip()
            patient_id = data.get("patient_id", "unknown")

            if not text:
                return jsonify({"error": "文本不能为空", "success": False}), 400

            result = preprocessor.preprocess_with_sections(text, patient_id)
            return jsonify({
                "success": True,
                "result": result,
                "message": f"成功解析 {len(result['case_reports'])} 条记录",
            })
        except Exception as exc:
            return jsonify({
                "error": f"预处理失败: {exc}",
                "success": False,
            }), 500

    @app.route("/api/generate-code", methods=["POST"])
    def generate_code():
        try:
            data = request.get_json() or {}
            clinical_query = data.get("clinical_query", "").strip()
            problem_type = data.get("problem_type")
            mode = (data.get("mode") or "agent").strip().lower()
            case_reports = data.get("case_reports") or data.get("emr_data") or []
            patient_id = data.get("patient_id", "P001")

            if not clinical_query:
                return jsonify({"error": "临床查询条件不能为空", "success": False}), 400
            if mode not in {"agent", "template", "auto"}:
                return jsonify({"error": "mode 必须是 agent、template 或 auto", "success": False}), 400

            parsed = nlp_processor.parse_clinical_query(clinical_query)
            query_type = parsed["type"]
            condition = parsed["condition"]

            if problem_type and problem_type != "auto":
                query_type = problem_type
                parsed = {**parsed, "type": query_type}

            generation_mode = mode
            generation_trace = []
            retrieved_examples = []
            repair_rounds = 0
            agent_error = None

            should_use_agent = mode == "agent" or (mode == "auto" and agent_config.has_api_key)
            if should_use_agent:
                try:
                    agent_result = agent_generator.generate(
                        clinical_query,
                        parsed,
                        case_reports=case_reports,
                        patient_id=patient_id,
                        execute_for_validation=bool(case_reports),
                    )
                    code = agent_result["code"]
                    generation_mode = "agent"
                    generation_trace = agent_result["generation_trace"]
                    retrieved_examples = agent_result["retrieved_examples"]
                    repair_rounds = agent_result["repair_rounds"]
                except Exception as exc:
                    agent_error = str(exc)
                    if mode == "agent":
                        return jsonify({
                            "error": f"Agent代码生成失败: {agent_error}",
                            "success": False,
                            "generation_mode": "agent",
                            "generation_trace": [{
                                "step": "agent_generation",
                                "status": "failed",
                                "message": agent_error,
                            }],
                        }), 500
                    code = code_generator.generate_code(query_type, condition)
                    generation_mode = "template"
                    generation_trace = [{
                        "step": "auto_fallback",
                        "status": "warning",
                        "message": f"Agent不可用，已回退模板生成: {agent_error}",
                    }]
            else:
                code = code_generator.generate_code(query_type, condition)
                generation_mode = "template"
                if mode == "auto" and not agent_config.has_api_key:
                    generation_trace = [{
                        "step": "auto_fallback",
                        "status": "warning",
                        "message": "未配置 DEEPSEEK_API_KEY，已使用模板生成",
                    }]
                else:
                    generation_trace = [{
                        "step": "template_generation",
                        "status": "success",
                        "message": "已使用本地模板生成代码",
                    }]

            code_id = str(uuid.uuid4())

            return jsonify({
                "success": True,
                "code_id": code_id,
                "code": code,
                "generation_mode": generation_mode,
                "generation_trace": generation_trace,
                "retrieved_examples": retrieved_examples,
                "repair_rounds": repair_rounds,
                "metadata": {
                    "query_type": query_type,
                    "condition": condition,
                    "clinical_query": clinical_query,
                    "generated_at": datetime.now().isoformat(),
                    "code_lines": len(code.split("\n")),
                    "agent_error": agent_error,
                },
                "message": "代码生成成功",
            })
        except Exception as exc:
            return jsonify({
                "error": f"代码生成失败: {exc}",
                "success": False,
            }), 500

    @app.route("/api/agent-generate-and-run", methods=["POST"])
    def agent_generate_and_run():
        try:
            data = request.get_json() or {}
            clinical_query = data.get("clinical_query", "").strip()
            patient_id = data.get("patient_id", "P001")
            case_reports = data.get("case_reports") or data.get("emr_data") or []

            if not clinical_query:
                return jsonify({"error": "临床查询条件不能为空", "success": False}), 400
            if not case_reports:
                return jsonify({"error": "病历数据不能为空", "success": False}), 400
            if not agent_config.has_api_key:
                return jsonify({
                    "error": "缺少 DEEPSEEK_API_KEY，无法执行真实 Agent 生成",
                    "success": False,
                }), 400

            parsed = nlp_processor.parse_clinical_query(clinical_query)
            agent_result = agent_generator.generate(
                clinical_query,
                parsed,
                case_reports=case_reports,
                patient_id=patient_id,
                execute_for_validation=True,
            )
            execution_result = agent_result.get("execution_result")
            if not execution_result or not execution_result.get("success"):
                return jsonify({
                    "error": "Agent生成的代码未能通过沙盒执行",
                    "success": False,
                    "code": agent_result["code"],
                    "generation_mode": "agent",
                    "generation_trace": agent_result["generation_trace"],
                    "retrieved_examples": agent_result["retrieved_examples"],
                    "repair_rounds": agent_result["repair_rounds"],
                    "execution_result": execution_result,
                }), 500

            bundle = execution_result["bundle"]
            entries = bundle.get("entry", [])
            positive_count = len([
                entry
                for entry in entries
                if entry.get("resource", {}).get("interpretation", [{}])[0].get("coding", [{}])[0].get("code") == "POS"
            ])

            return jsonify({
                "success": True,
                "code": agent_result["code"],
                "generation_mode": "agent",
                "generation_trace": agent_result["generation_trace"],
                "retrieved_examples": agent_result["retrieved_examples"],
                "repair_rounds": agent_result["repair_rounds"],
                "result": bundle,
                "summary": {
                    "total_resources": bundle.get("total", 0),
                    "positive_matches": positive_count,
                    "patient_id": patient_id,
                },
                "metadata": {
                    "query_type": parsed["type"],
                    "condition": parsed["condition"],
                    "clinical_query": clinical_query,
                    "generated_at": datetime.now().isoformat(),
                    "code_lines": len(agent_result["code"].split("\n")),
                },
                "message": "Agent生成、执行与验证完成",
            })
        except Exception as exc:
            return jsonify({
                "error": f"Agent生成执行失败: {exc}",
                "success": False,
            }), 500

    @app.route("/api/execute-code", methods=["POST"])
    def execute_code():
        try:
            data = request.get_json() or {}
            code = data.get("code")
            code_id = data.get("code_id")
            patient_id = data.get("patient_id", "test-patient-123")
            case_reports = data.get("case_reports", [])

            if not code and not code_id:
                return jsonify({"error": "代码不能为空", "success": False}), 400

            if not case_reports:
                return jsonify({"error": "病历数据不能为空", "success": False}), 400

            if code_id and not code:
                return jsonify({
                    "error": "请先调用 /api/generate-code 获取代码",
                    "success": False,
                }), 400

            result = code_executor.execute(code, case_reports, patient_id)
            if not result["success"]:
                return jsonify({
                    "error": result.get("error", "执行失败"),
                    "success": False,
                    "details": result,
                }), 500

            bundle = result["bundle"]
            entries = bundle.get("entry", [])
            positive_count = len([
                entry
                for entry in entries
                if entry.get("resource", {}).get("interpretation", [{}])[0].get("coding", [{}])[0].get("code") == "POS"
            ])

            return jsonify({
                "success": True,
                "result": bundle,
                "summary": {
                    "total_resources": bundle.get("total", 0),
                    "positive_matches": positive_count,
                    "patient_id": patient_id,
                },
                "message": f"找到 {positive_count} 条符合条件",
            })
        except Exception as exc:
            return jsonify({
                "error": f"代码执行失败: {exc}",
                "success": False,
            }), 500

    @app.route("/api/patients", methods=["GET"])
    def get_patients():
        return jsonify({
            "success": True,
            "patients": ALL_PATIENTS,
            "count": len(ALL_PATIENTS),
        })

    @app.route("/api/test-examples", methods=["GET"])
    def get_test_examples():
        return jsonify({
            "success": True,
            "queries": SAMPLE_QUERIES,
            "sample_texts": {
                "full": SAMPLE_CLINICAL_TEXT,
                "short": SHORT_CLINICAL_TEXT,
            },
        })

    return app


app = create_app()


if __name__ == "__main__":
    print("=" * 60)
    print("医学NLP代码自动生成Agent后端服务 v4.1.0")
    print("=" * 60)
    print("服务地址: http://localhost:5000")
    print("API端点:")
    print("  GET  /api/health        - 健康检查")
    print("  POST /api/preprocess    - 预处理非结构化文本")
    print("  POST /api/generate-code - 生成NLP代码")
    print("  POST /api/execute-code  - 执行代码")
    print("  GET  /api/patients      - 患者数据")
    print("  GET  /api/test-examples - 测试示例")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=True)
