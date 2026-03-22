#!/bin/bash

# WSL Deployment Script for CCTV Suspect Detection System

echo "=========================================="
echo "   WSL Deployment - CCTV Suspect System   "
echo "=========================================="

# 1. Update system and install dependencies
echo "[INFO] Updating system packages..."
sudo apt-get update

echo "[INFO] Installing system dependencies..."
# libgl1 and libglib2.0-0 are required for OpenCV
sudo apt-get install -y python3 python3-pip python3-venv libgl1 libglib2.0-0

# 2. Create Virtual Environment
echo "[INFO] Setting up Python virtual environment..."
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    echo "[SUCCESS] Virtual environment created."
else
    echo "[INFO] Virtual environment already exists."
fi

# 3. Activate Virtual Environment
source .venv/bin/activate

# 4. Install Python Dependencies
echo "[INFO] Installing Python requirements..."
pip install --upgrade pip
pip install -r requirements.txt

# 5. Run Application
echo "=========================================="
echo "[SUCCESS] Setup complete!"
echo "[INFO] Starting application..."
echo "[INFO] Access at http://localhost:5000"
echo "=========================================="

python3 app.py
