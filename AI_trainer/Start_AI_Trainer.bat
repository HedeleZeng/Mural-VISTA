@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
    echo Creating the local AI Trainer environment...
    py -3.12 -m venv .venv || goto setup_error
)
if not exist ".venv\ready" (
    echo First launch - downloading dependencies. This may take several minutes.
    nvidia-smi --list-gpus >nul 2>&1
    if not errorlevel 1 (
        "%PY%" -m pip install torch==2.9.0 --index-url https://download.pytorch.org/whl/cu126 || goto setup_error
    )
    "%PY%" -m pip install -r requirements.txt || goto setup_error
    echo ready > ".venv\ready"
)
"%PY%" Mural_VISTA_AI_Trainer_261220_v1.py
if errorlevel 1 pause
exit /b

:setup_error
echo Setup failed. Check Python 3.12 with the Python launcher and your internet connection.
pause
exit /b 1
