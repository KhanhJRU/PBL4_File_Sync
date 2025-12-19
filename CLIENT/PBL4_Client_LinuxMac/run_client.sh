#!/bin/bash

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

clear
echo "============================================================"
echo "  PBL4 - FILE SYNCHRONIZATION CLIENT"
echo "============================================================"
echo ""
echo "Starting client..."
echo ""

# Detect Python command
if command -v python3 &> /dev/null; then
    PYTHON_CMD=python3
elif command -v python &> /dev/null; then
    PYTHON_CMD=python
else
    echo -e "${RED}[ERROR] Python not found!${NC}"
    echo "Please run setup.sh first."
    exit 1
fi

# Run client
$PYTHON_CMD client_config_gui.py

if [ $? -ne 0 ]; then
    echo ""
    echo -e "${RED}[ERROR] Failed to start client!${NC}"
    echo ""
    echo "Possible issues:"
    echo "  - Dependencies not installed (run ./setup.sh first)"
    echo "  - File client_config_gui.py not found"
    echo ""
fi

