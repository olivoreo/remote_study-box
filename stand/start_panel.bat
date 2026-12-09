@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo Close or disconnect Thonny before starting!

if not exist "pc_panel.py" (
    echo [ERROR] pc_panel.py not found in %CD%
    pause
    exit /b 1
)

set "PY_CMD="
for /f "delims=" %%i in ('where python 2^>nul') do (
    echo "%%i" | findstr /i "WindowsApps" >nul || (
        set "PY_CMD="%%i""
        goto :found_py
    )
)

for /f "delims=" %%i in ('where py 2^>nul') do (
    set "PY_CMD="%%i""
    goto :found_py
)

:found_py
if not defined PY_CMD (
    echo [ERROR] Real Python is not installed or not in PATH.
    echo Install Python 3 from https://www.python.org/downloads/ and check "Add python.exe to PATH".
    pause
    exit /b 1
)

echo Using Python: %PY_CMD%
%PY_CMD% -c "import serial" >nul 2>&1
if errorlevel 1 (
    echo Installing pyserial...
    %PY_CMD% -m pip install pyserial
)

echo Open in browser: http://127.0.0.1:8080
%PY_CMD% pc_panel.py
echo.
echo pc_panel.py exited.
pause
