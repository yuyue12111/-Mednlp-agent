@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" run_medical_agent_system.py
) else (
    python run_medical_agent_system.py
)
