#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VENV_PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"


def maybe_relaunch_with_venv() -> None:
    if not VENV_PYTHON.exists():
        return

    current_python = Path(sys.executable).resolve()
    target_python = VENV_PYTHON.resolve()
    if current_python == target_python:
        return

    if os.environ.get("MEDNLP_ALREADY_RELAUNCHED") == "1":
        return

    env = os.environ.copy()
    env["MEDNLP_ALREADY_RELAUNCHED"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run([str(target_python), __file__, *sys.argv[1:]], env=env)
    raise SystemExit(result.returncode)


def main() -> None:
    maybe_relaunch_with_venv()

    from scripts.run_medical_agent_system import main as run_main

    run_main()


if __name__ == "__main__":
    main()
