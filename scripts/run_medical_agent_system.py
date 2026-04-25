#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一启动脚本：
1. 启动 apps/backend/app.py
2. 打开 apps/frontend/index.html
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "apps" / "backend"
BACKEND_APP = BACKEND_DIR / "app.py"
FRONTEND_ENTRY = ROOT / "apps" / "frontend" / "index.html"
HEALTH_URL = "http://127.0.0.1:5000/api/health"


def is_port_open(host: str = "127.0.0.1", port: int = 5000) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        return sock.connect_ex((host, port)) == 0


def wait_for_backend(timeout_seconds: int = 12) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        if is_port_open():
            return True
        time.sleep(0.5)
    return False


def start_backend() -> subprocess.Popen[str] | None:
    if is_port_open():
        print("后端已在运行: http://127.0.0.1:5000")
        return None

    if not BACKEND_APP.exists():
        raise FileNotFoundError(f"未找到后端入口: {BACKEND_APP}")

    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    process = subprocess.Popen(
        [sys.executable, str(BACKEND_APP)],
        cwd=str(BACKEND_DIR),
        env=env,
    )

    if wait_for_backend():
        print("后端启动成功: http://127.0.0.1:5000")
    else:
        print("后端进程已启动，但健康检查尚未确认通过。")

    return process


def open_frontend() -> None:
    if not FRONTEND_ENTRY.exists():
        raise FileNotFoundError(f"未找到前端入口: {FRONTEND_ENTRY}")

    if os.environ.get("MEDNLP_SKIP_BROWSER") == "1":
        print(f"已跳过自动打开前端，可手动访问: {FRONTEND_ENTRY}")
        return

    webbrowser.open(FRONTEND_ENTRY.resolve().as_uri())
    print(f"前端已打开: {FRONTEND_ENTRY}")


def main() -> None:
    print("=" * 60)
    print("医学 NLP 代码自动生成 Agent 系统")
    print("=" * 60)
    print(f"项目根目录: {ROOT}")
    print(f"当前 Python: {sys.executable}")

    backend_process = start_backend()
    open_frontend()

    print("\n常用地址:")
    print(f"  健康检查: {HEALTH_URL}")
    print(f"  前端页面: {FRONTEND_ENTRY}")

    if backend_process is None:
        return

    try:
        backend_process.wait()
    except KeyboardInterrupt:
        print("\n正在停止后端服务...")
        backend_process.terminate()
        try:
            backend_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            backend_process.kill()


if __name__ == "__main__":
    main()
