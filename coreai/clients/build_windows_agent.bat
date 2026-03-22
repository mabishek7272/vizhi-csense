@echo off
cd /d "%~dp0"
echo ==========================================
echo   vFocusAI Agent - Windows Builder
echo ==========================================
echo.

:: Check for Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python from https://www.python.org/downloads/
    echo and make sure to check "Add Python to PATH" during installation.
    pause
    exit /b
)

echo [1/3] Installing dependencies...
pip install opencv-python websockets pyinstaller numpy PyJWT
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b
)

echo.
echo [2/3] Building executable...
pyinstaller --onefile --name vFocus-Agent stream_client.py
if %errorlevel% neq 0 (
    echo [ERROR] Build failed.
    pause
    exit /b
)

echo.
echo [3/3] Cleanup...
del /q vFocus-Agent.spec
rmdir /s /q build

echo.
echo ==========================================
echo   SUCCESS! 
echo   Your app is ready at: dist\vFocus-Agent.exe
echo ==========================================
echo.
pause
