@echo off
cls
color 0A
echo ============================================================
echo   PBL4 - FILE SYNCHRONIZATION CLIENT
echo   AUTO SETUP SCRIPT FOR WINDOWS
echo ============================================================
echo.

REM Check Python installation
echo [1/4] Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    color 0C
    echo.
    echo [ERROR] Python is not installed!
    echo.
    echo Please download and install Python from:
    echo https://www.python.org/downloads/
    echo.
    echo Make sure to check "Add Python to PATH" during installation!
    echo.
    pause
    exit /b 1
)

python --version
echo [OK] Python is installed!
echo.

REM Check pip
echo [2/4] Checking pip...
python -m pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] pip not found. Installing pip...
    python -m ensurepip --default-pip
)
echo [OK] pip is ready!
echo.

REM Upgrade pip
echo [3/4] Upgrading pip to latest version...
python -m pip install --upgrade pip --quiet
echo [OK] pip upgraded!
echo.

REM Install dependencies
echo [4/4] Installing dependencies...
echo Installing watchdog...
python -m pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    color 0C
    echo.
    echo [ERROR] Failed to install dependencies!
    echo Please check your internet connection and try again.
    echo.
    pause
    exit /b 1
)
echo [OK] All dependencies installed!
echo.

REM Success message
color 0A
echo ============================================================
echo   INSTALLATION COMPLETED SUCCESSFULLY!
echo ============================================================
echo.
echo You can now run the client:
echo   - Double-click: run_client.bat
echo   - Or command: python client_config_gui.py
echo.
echo ============================================================
echo.
pause

