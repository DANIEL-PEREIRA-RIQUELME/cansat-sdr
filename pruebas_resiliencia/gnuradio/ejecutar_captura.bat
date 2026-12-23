@echo off
setlocal
if not defined CONDA_ROOT set "CONDA_ROOT=%USERPROFILE%\radioconda"
set "SCRIPT=%~dp0captura_iq_raw.py"

if not exist "%CONDA_ROOT%\Scripts\activate.bat" (
    echo [ERROR] No se encuentra radioconda en %CONDA_ROOT%.
    pause
    exit /b 1
)

call "%CONDA_ROOT%\Scripts\activate.bat" "%CONDA_ROOT%"
python "%SCRIPT%"
if errorlevel 1 pause
endlocal
