# -*- coding: utf-8 -*-
"""Agentic code generation pipeline for medical NLP tasks."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from agent_config import AgentConfig
from agent_knowledge import DomainKnowledgeBase, KnowledgeExample
from agent_validator import strip_markdown_code_fence, validate_generated_code
from code_executor import CodeExecutor
from deepseek_client import DeepSeekClient


class AgentCodeGenerator:
    def __init__(
        self,
        project_root: Path,
        config: AgentConfig,
        executor: CodeExecutor,
        llm_client: Optional[DeepSeekClient] = None,
    ) -> None:
        self.project_root = project_root
        self.config = config
        self.executor = executor
        self.knowledge_base = DomainKnowledgeBase(project_root)
        self.llm_client = llm_client or DeepSeekClient(config)

    def generate(
        self,
        clinical_query: str,
        parsed_query: Dict[str, Any],
        case_reports: Optional[List[Dict[str, Any]]] = None,
        patient_id: str = "P001",
        execute_for_validation: bool = False,
    ) -> Dict[str, Any]:
        query_type = parsed_query.get("type", "unknown")
        examples = self.knowledge_base.retrieve(clinical_query, query_type=query_type, top_k=3)
        trace: List[Dict[str, Any]] = [{
            "step": "knowledge_retrieval",
            "status": "success",
            "message": f"检索到 {len(examples)} 个相似任务",
        }]

        prompt = self._build_generation_prompt(clinical_query, parsed_query, examples)
        trace.append({
            "step": "prompt_build",
            "status": "success",
            "message": "已构造包含任务、FHIR约束、参考代码和输出格式的Prompt",
        })

        response = self.llm_client.chat([
            {"role": "system", "content": self._system_prompt()},
            {"role": "user", "content": prompt},
        ])
        code = strip_markdown_code_fence(response.content)
        trace.append({
            "step": "llm_generation",
            "status": "success",
            "message": f"模型 {response.model} 已返回代码",
        })

        validation = validate_generated_code(code)
        if not validation.success:
            trace.append({
                "step": "static_validation",
                "status": "failed",
                "message": "；".join(validation.errors),
            })
            code = self._repair_code(clinical_query, parsed_query, examples, code, "静态校验失败：" + "；".join(validation.errors), trace)
        else:
            trace.append({
                "step": "static_validation",
                "status": "success",
                "message": "代码结构校验通过",
            })

        execution_result = None
        repair_rounds = 0
        if execute_for_validation and case_reports:
            execution_result = self.executor.execute(code, case_reports, patient_id)
            trace.append({
                "step": "sandbox_execution",
                "status": "success" if execution_result.get("success") else "failed",
                "message": "沙盒执行通过" if execution_result.get("success") else execution_result.get("error", "沙盒执行失败"),
            })
            while not execution_result.get("success") and repair_rounds < self.config.max_repair_rounds:
                repair_rounds += 1
                error_message = _format_execution_error(execution_result)
                code = self._repair_code(clinical_query, parsed_query, examples, code, error_message, trace, repair_rounds)
                execution_result = self.executor.execute(code, case_reports, patient_id)
                trace.append({
                    "step": f"repair_execution_{repair_rounds}",
                    "status": "success" if execution_result.get("success") else "failed",
                    "message": "修复后执行通过" if execution_result.get("success") else execution_result.get("error", "修复后仍失败"),
                })

        return {
            "code": code,
            "model": self.config.model,
            "generation_trace": trace,
            "retrieved_examples": [self._example_summary(example) for example in examples],
            "repair_rounds": repair_rounds,
            "execution_result": execution_result,
        }

    def _repair_code(
        self,
        clinical_query: str,
        parsed_query: Dict[str, Any],
        examples: List[KnowledgeExample],
        broken_code: str,
        error_message: str,
        trace: List[Dict[str, Any]],
        repair_round: int = 0,
    ) -> str:
        repair_prompt = self._build_repair_prompt(clinical_query, parsed_query, examples, broken_code, error_message)
        response = self.llm_client.chat([
            {"role": "system", "content": self._system_prompt()},
            {"role": "user", "content": repair_prompt},
        ])
        repaired = strip_markdown_code_fence(response.content)
        validation = validate_generated_code(repaired)
        trace.append({
            "step": f"code_repair_{repair_round or 1}",
            "status": "success" if validation.success else "failed",
            "message": "修复代码结构校验通过" if validation.success else "；".join(validation.errors),
        })
        if not validation.success:
            raise RuntimeError("Agent修复后仍未通过静态校验：" + "；".join(validation.errors))
        return repaired

    @staticmethod
    def _system_prompt() -> str:
        return (
            "你是医学NLP代码生成Agent，只输出可运行的Python代码。"
            "不要输出Markdown解释。代码必须安全、可执行、无网络调用，"
            "必须定义 FHIRResourceBundleGenerator 类，并实现 parse_clinical_text_to_fhir_bundle。"
        )

    def _build_generation_prompt(
        self,
        clinical_query: str,
        parsed_query: Dict[str, Any],
        examples: List[KnowledgeExample],
    ) -> str:
        example_blocks = "\n\n".join(self._example_block(example, idx) for idx, example in enumerate(examples, start=1))
        return f"""
请根据临床筛选条件生成一个完整 Python NLP 程序。

筛选条件：
{clinical_query}

系统解析结果：
{parsed_query}

硬性要求：
1. 只输出 Python 代码，不要输出 Markdown 代码块。
2. 必须包含 class FHIRResourceBundleGenerator。
3. __init__ 必须能接收 fhir_api_base: str，最好提供默认值。
4. 必须实现 parse_clinical_text_to_fhir_bundle(self, patient_id, case_reports, ai_algorithm_type="nlp")。
5. case_reports 是 List[Dict[str, str]]，每条包含 text、timestamp、topic。
6. 输出必须是 FHIR Bundle dict，resourceType 为 Bundle，entry 中放 Observation/Condition/Consent 等资源。
7. 不要访问外部网络，不要读写本地文件，不要导入 subprocess/socket/shutil。
8. 优先使用规则、正则、关键词、BertTokenizer思想进行医学文本解析；如果不确定，保持确定性规则实现。

可参考的垂域任务、FHIR定义和历史代码如下：
{example_blocks}
""".strip()

    def _build_repair_prompt(
        self,
        clinical_query: str,
        parsed_query: Dict[str, Any],
        examples: List[KnowledgeExample],
        broken_code: str,
        error_message: str,
    ) -> str:
        example_blocks = "\n\n".join(self._example_block(example, idx, include_code=False) for idx, example in enumerate(examples, start=1))
        return f"""
下面的 Python 医学NLP代码没有通过校验或沙盒执行。请修复它。

筛选条件：
{clinical_query}

系统解析结果：
{parsed_query}

错误信息：
{error_message}

相关FHIR参考：
{example_blocks}

待修复代码：
```python
{broken_code}
```

修复要求：
1. 只输出完整 Python 代码。
2. 保留 FHIRResourceBundleGenerator 和 parse_clinical_text_to_fhir_bundle。
3. 修复后代码必须可直接执行并返回 JSON 可序列化的 FHIR Bundle dict。
""".strip()

    @staticmethod
    def _example_block(example: KnowledgeExample, index: int, include_code: bool = True) -> str:
        code_part = f"\n参考NLP代码：\n```python\n{example.reference_code[:9000]}\n```" if include_code and example.reference_code else ""
        return f"""
示例 {index}: {example.task_id} ({example.split}, {example.label}, score={example.score})
问题：{example.question}
FHIR FSH：
```text
{example.fhir_fsh[:5000]}
```{code_part}
""".strip()

    @staticmethod
    def _example_summary(example: KnowledgeExample) -> Dict[str, Any]:
        return {
            "task_id": example.task_id,
            "label": example.label,
            "split": example.split,
            "question": example.question,
            "score": example.score,
            "path": example.path,
            "has_reference_code": bool(example.reference_code),
            "has_fhir_fsh": bool(example.fhir_fsh),
        }


def _format_execution_error(result: Dict[str, Any]) -> str:
    return "\n".join([
        f"error: {result.get('error', '')}",
        f"stderr: {result.get('stderr', '')}",
        f"stdout: {result.get('output', '')}",
    ]).strip()
