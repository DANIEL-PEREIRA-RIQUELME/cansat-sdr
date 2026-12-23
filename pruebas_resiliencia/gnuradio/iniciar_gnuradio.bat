@echo off
setlocal
if not defined CONDA_ROOT set "CONDA_ROOT=%USERPROFILE%\radioconda"
set "FLOWGRAPH=%~dp0captura_iq_raw.grc"

if not exist "%CONDA_ROOT%\Scripts\gnuradio-companion.exe" (
    echo [ERROR] No se encuentra radioconda en %CONDA_ROOT%.
    pause
    exit /b 1
)

call "%CONDA_ROOT%\Scripts\activate.bat" "%CONDA_ROOT%"
start "" "%CONDA_ROOT%\Scripts\gnuradio-companion.exe" "%FLOWGRAPH%"
endlocal
