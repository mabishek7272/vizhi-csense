#!/bin/bash
set -e

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  vFocusAI CLEAN RESET & DEPLOY"
echo "  Ubuntu Server - 103.118.158.161"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
    echo "❌ Please do not run as root. Run as regular user."
    exit 1
fi

SERVER_IP="103.118.158.161"
SSH_PORT="18755"
SSH_USER="ubuntu"
SSH_CMD="ssh -p $SSH_PORT $SSH_USER@$SERVER_IP"

echo "⚠️  WARNING: This will DELETE existing deployment and database on the server!"
echo "   Server: $SERVER_IP"
read -p "Are you sure? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Cancelled."
    exit 1
fi

echo ""
echo "🔄 Step 1: Cleaning server..."
$SSH_CMD "sudo systemctl stop vfocusai nginx || true"
$SSH_CMD "sudo rm -rf /opt/vfocusai"
$SSH_CMD "sudo rm -f /etc/systemd/system/vfocusai.service"
$SSH_CMD "sudo rm -f /etc/nginx/sites-enabled/vfocusai"
$SSH_CMD "sudo rm -f /etc/nginx/sites-available/vfocusai"
$SSH_CMD "sudo systemctl daemon-reload"
echo "✅ Server cleaned."

echo ""
echo "📂 Step 2: Transferring fresh files..."
# Delete old transfer folder if exists on server
$SSH_CMD "rm -rf ~/vizhi"

rsync -avz -e "ssh -p $SSH_PORT" \
  --exclude='node_modules' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='venv' \
  --exclude='.venv' \
  --exclude='android' \
  --exclude='dist' \
  ~/vizhi/ \
  $SSH_USER@$SERVER_IP:~/vizhi/
echo "✅ Files transferred."

echo ""
echo "🚀 Step 3: Running fresh deployment..."
$SSH_CMD "chmod +x ~/vizhi/deploy/scripts/*.sh"

# Run setup_server.sh (installs dependencies)
echo "   [1/4] Installing system dependencies..."
$SSH_CMD "cd ~/vizhi && ./deploy/scripts/setup_server.sh"

# Run deploy_backend.sh (sets up app)
echo "   [2/4] Deploying backend application..."
$SSH_CMD "cd ~/vizhi && ./deploy/scripts/deploy_backend.sh"

# Run deploy_frontend.sh (optional, builds web app)
echo "   [3/4] Deploying web interface..."
$SSH_CMD "cd ~/vizhi && ./deploy/scripts/deploy_frontend.sh"

echo "   [4/4] Configuring services & permissions..."
# Create PID directory and model cache directory
$SSH_CMD "sudo mkdir -p /var/run/vfocusai && sudo chown www-data:www-data /var/run/vfocusai"
$SSH_CMD "sudo mkdir -p /var/log/vfocusai && sudo chown -R www-data:www-data /var/log/vfocusai"
$SSH_CMD "sudo mkdir -p /var/www/.insightface && sudo chown -R www-data:www-data /var/www"
# Copy cached models if they exist in ubuntu home
$SSH_CMD "if [ -d ~/.insightface ]; then sudo cp -r ~/.insightface/models /var/www/.insightface/; sudo chown -R www-data:www-data /var/www/.insightface; fi"

# Run final configuration
$SSH_CMD "cd ~/vizhi && ./deploy/scripts/configure_services.sh"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ CLEAN DEPLOYMENT COMPLETE!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "App URL: http://$SERVER_IP"
echo "API URL: http://$SERVER_IP/api"
