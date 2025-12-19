#!/bin/bash

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

clear
echo "============================================================"
echo "  PBL4 - FILE SYNCHRONIZATION CLIENT"
echo "  AUTO SETUP SCRIPT FOR LINUX/MAC"
echo "============================================================"
echo ""

# Check Python installation
echo "[1/4] Checking Python installation..."
if command -v python3 &> /dev/null; then
    PYTHON_CMD=python3
elif command -v python &> /dev/null; then
    PYTHON_CMD=python
else
    echo -e "${RED}[ERROR] Python is not installed!${NC}"
    echo ""
    echo "Please install Python 3.7+ first:"
    echo "  Ubuntu/Debian: sudo apt install python3 python3-pip"
    echo "  Fedora/RHEL:   sudo dnf install python3 python3-pip"
    echo "  macOS:         brew install python3"
    echo ""
    exit 1
fi

$PYTHON_CMD --version
echo -e "${GREEN}[OK] Python is installed!${NC}"
echo ""

# Check pip
echo "[2/4] Checking pip..."
if ! $PYTHON_CMD -m pip --version &> /dev/null; then
    echo -e "${YELLOW}[WARNING] pip not found. Installing pip...${NC}"
    $PYTHON_CMD -m ensurepip --default-pip
fi
echo -e "${GREEN}[OK] pip is ready!${NC}"
echo ""

# Upgrade pip
echo "[3/4] Upgrading pip to latest version..."
$PYTHON_CMD -m pip install --upgrade pip --quiet
echo -e "${GREEN}[OK] pip upgraded!${NC}"
echo ""

# Install dependencies
echo "[4/4] Installing dependencies..."
echo "Installing watchdog..."
$PYTHON_CMD -m pip install -r requirements.txt --quiet
if [ $? -ne 0 ]; then
    echo -e "${RED}[ERROR] Failed to install dependencies!${NC}"
    echo "Please check your internet connection and try again."
    echo ""
    exit 1
fi
echo -e "${GREEN}[OK] All dependencies installed!${NC}"
echo ""

# Make run script executable
chmod +x run_client.sh

# Success message
echo "============================================================"
echo -e "  ${GREEN}INSTALLATION COMPLETED SUCCESSFULLY!${NC}"
echo "============================================================"
echo ""
echo "You can now run the client:"
echo "  - Command: ./run_client.sh"
echo "  - Or:      python3 client_config_gui.py"
echo ""
echo "============================================================"
echo ""

