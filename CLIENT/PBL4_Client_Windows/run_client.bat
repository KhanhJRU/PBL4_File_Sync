@echo off
cls
color 0B
echo ============================================================
echo   PBL4 - FILE SYNCHRONIZATION CLIENT
echo ============================================================
echo.
echo Starting client...
echo.
python client_config_gui.py
if %errorlevel% neq 0 (
    color 0C
    echo.
    echo [ERROR] Failed to start client!
    echo.
    echo Possible issues:
    echo   - Python not installed
    echo   - Dependencies not installed (run setup.bat first)
    echo   - File client_config_gui.py not found
    echo.
    pause
)

