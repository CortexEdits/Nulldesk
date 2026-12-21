@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\activate.bat (
    echo Creating virtual environment...
    py -3 -m venv .venv
    if errorlevel 1 goto :nopython
    call .venv\Scripts\activate.bat
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    if errorlevel 1 goto :fail
) else (
    call .venv\Scripts\activate.bat
)
python main.py
if errorlevel 1 pause
exit /b 0

:nopython
echo.
echo Python 3.11+ was not found. Install it from python.org
echo and tick "Add python.exe to PATH" / "py launcher".
pause
exit /b 1

:fail
echo.
echo Install failed. Scroll up to see the error.
pause
exit /b 1
