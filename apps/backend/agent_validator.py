# -*- coding: utf-8 -*-
"""Validation and cleanup utilities for LLM generated Python code."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from typing import List


@dataclass
class ValidationResult:
    success: bool
    errors: List[str]


def strip_markdown_code_fence(text: str) -> str:
    content = (text or "").strip()
    fence_match = re.search(r"```(?:python|py)?\s*(.*?)```", content, re.IGNORECASE | re.DOTALL)
    if fence_match:
        return fence_match.group(1).strip()
    return content


def validate_generated_code(code: str) -> ValidationResult:
    errors: List[str] = []
    cleaned = strip_markdown_code_fence(code)

    if not cleaned:
        return ValidationResult(False, ["模型没有返回代码"])

    try:
        tree = ast.parse(cleaned)
    except SyntaxError as exc:
        return ValidationResult(False, [f"Python语法错误: {exc.msg} (line {exc.lineno})"])

    generator_class = None
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == "FHIRResourceBundleGenerator":
            generator_class = node
            break

    if generator_class is None:
        errors.append("缺少 FHIRResourceBundleGenerator 类")
    else:
        method_names = {node.name for node in generator_class.body if isinstance(node, ast.FunctionDef)}
        if "__init__" not in method_names:
            errors.append("FHIRResourceBundleGenerator 缺少 __init__ 方法")
        if "parse_clinical_text_to_fhir_bundle" not in method_names:
            errors.append("FHIRResourceBundleGenerator 缺少 parse_clinical_text_to_fhir_bundle 方法")

    blocked_imports = {"subprocess", "socket", "shutil"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_name = alias.name.split(".", 1)[0]
                if root_name in blocked_imports:
                    errors.append(f"不允许导入高风险模块: {alias.name}")
        elif isinstance(node, ast.ImportFrom) and node.module:
            root_name = node.module.split(".", 1)[0]
            if root_name in blocked_imports:
                errors.append(f"不允许导入高风险模块: {node.module}")

    return ValidationResult(not errors, errors)
