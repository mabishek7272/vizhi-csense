#!/bin/bash
cd "$(dirname "$0")"
echo "=========================================="
echo "  vFocusAI Agent - Linux Builder"
echo "=========================================="
echo ""

# Check for Python
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python is not installed or not in PATH."
    echo "Please install Python using your package manager."
    echo "Example: sudo apt install python3 python3-pip"
    exit 1
fi

echo "[1/4] Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "[ERROR] Failed to create virtual environment."
        exit 1
    fi
fi

echo ""
echo "[2/4] Installing dependencies..."
./venv/bin/pip install opencv-python websockets pyinstaller numpy
if [ $? -ne 0 ]; then
    echo "[ERROR] Failed to install dependencies."
    exit 1
fi

echo ""
echo "[3/4] Building executable..."
./venv/bin/pyinstaller --onefile --name vFocus-Agent stream_client.py
if [ $? -ne 0 ]; then
    echo "[ERROR] Build failed."
    exit 1
fi

echo ""
echo "[4/4] Cleanup..."
rm -f vFocus-Agent.spec
rm -rf build

echo ""
echo "=========================================="
echo "  SUCCESS! "
echo "  Your app is ready at: dist/vFocus-Agent"
echo "=========================================="
echo ""
