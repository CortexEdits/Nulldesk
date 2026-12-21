@echo off
cd /d "%~dp0"
echo === NullDesk: building .exe ===

if not exist .venv\Scripts\activate.bat (
    echo [1/4] Creating virtual environment...
    py -3 -m venv .venv
    if errorlevel 1 goto :nopython
)
call .venv\Scripts\activate.bat

echo [2/4] Installing dependencies...
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
if errorlevel 1 goto :fail

if not exist assets\icon.ico (
    echo [3/4] Creating icon...
    python scripts\make_icon.py
) else (
    echo [3/4] Icon found.
)

echo [4/4] Building NullDesk.exe...
pyinstaller NullDesk.spec --noconfirm --clean
if errorlevel 1 goto :fail

echo.
echo DONE: dist\NullDesk.exe
echo data\ and logs\ folders will appear next to the .exe on first run.
explorer dist
pause
exit /b 0

:nopython
echo.
echo Python 3.11+ was not found. Install it from python.org
echo and tick "Add python.exe to PATH" / "py launcher".
pause
exit /b 1

:fail
echo.
echo BUILD FAILED. Scroll up to see the error.
pause
exit /b 1
