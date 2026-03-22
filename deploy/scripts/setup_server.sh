#!/bin/bash
set -e

echo "=== vFocusAI Server Setup ==="
echo "Setting up Ubuntu server for vFocusAI deployment"
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
    echo "❌ Please do not run as root. Run as regular user with sudo access."
    exit 1
fi

# Update system
echo "📦 Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install system dependencies
echo "📦 Installing system dependencies..."
sudo apt install -y \
    python3.10 \
    python3-pip \
    python3-venv \
    nginx \
    git \
    build-essential \
    libopencv-dev \
    python3-opencv \
    ffmpeg \
    sqlite3 \
    curl \
    wget \
    htop \
    ufw

# Install Node.js 20 (for web interface build)
echo "📦 Installing Node.js..."
if ! command -v node &> /dev/null; then
    curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
    sudo apt install -y nodejs
else
    echo "✅ Node.js already installed: $(node --version)"
fi

# Create application directory
echo "📁 Creating application directories..."
sudo mkdir -p /opt/vfocusai
sudo chown $USER:$USER /opt/vfocusai

# Create log directory
sudo mkdir -p /var/log/vfocusai
sudo chown www-data:www-data /var/log/vfocusai

# Create backup directory
sudo mkdir -p /backup/vfocusai
sudo chown $USER:$USER /backup/vfocusai

echo ""
echo "✅ Server setup complete!"
echo ""
echo "Next steps:"
echo "  1. Run: ./deploy/scripts/deploy_backend.sh"
echo "  2. Run: ./deploy/scripts/deploy_frontend.sh"
echo "  3. Run: ./deploy/scripts/configure_services.sh"
