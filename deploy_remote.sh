#!/bin/bash
# Remote deployment executor
# Connects to server and runs deployment script

set -e

SERVER="ubuntu@103.118.158.161"
PORT="18755"
PASSWORD="v9BJKpley8tdFA"

echo "🚀 Starting Remote Deployment to Server"
echo "========================================"
echo ""
echo "Server: $SERVER"
echo "Port: $PORT"
echo ""

# Use sshpass if available, otherwise prompt for password
if command -v sshpass &> /dev/null; then
    echo "Using sshpass for authentication..."
    sshpass -p "$PASSWORD" ssh -p $PORT $SERVER << 'ENDSSH'
        set -e
        echo "📦 Extracting deployment package..."
        cd /tmp
        tar -xzf vizhi-deploy.tar.gz
        
        echo "🔧 Making deployment script executable..."
        chmod +x deploy_server.sh
        
        echo "🚀 Running deployment script..."
        sudo ./deploy_server.sh
ENDSSH
else
    echo "⚠️  sshpass not found. You'll need to enter password manually."
    echo "Password: $PASSWORD"
    echo ""
    ssh -p $PORT $SERVER << 'ENDSSH'
        set -e
        echo "📦 Extracting deployment package..."
        cd /tmp
        tar -xzf vizhi-deploy.tar.gz
        
        echo "🔧 Making deployment script executable..."
        chmod +x deploy_server.sh
        
        echo "🚀 Running deployment script..."
        sudo ./deploy_server.sh
ENDSSH
fi

echo ""
echo "========================================"
echo "✅ Deployment Complete!"
echo "========================================"
