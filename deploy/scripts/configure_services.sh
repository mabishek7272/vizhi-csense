#!/bin/bash
set -e

echo "=== Configuring vFocusAI Services ==="

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
    echo "❌ Please do not run as root. Run as regular user with sudo access."
    exit 1
fi

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_DIR="$(dirname "$SCRIPT_DIR")"

echo "📂 Deploy directory: $DEPLOY_DIR"

# Configure Nginx
echo "🌐 Configuring Nginx..."
sudo cp "$DEPLOY_DIR/nginx/vfocusai" /etc/nginx/sites-available/vfocusai

# Remove default site
sudo rm -f /etc/nginx/sites-enabled/default

# Enable vFocusAI site
sudo ln -sf /etc/nginx/sites-available/vfocusai /etc/nginx/sites-enabled/vfocusai

# Test Nginx configuration
echo "🧪 Testing Nginx configuration..."
sudo nginx -t

# Restart Nginx
echo "🔄 Restarting Nginx..."
sudo systemctl restart nginx
sudo systemctl enable nginx

# Configure systemd service
echo "⚙️  Configuring systemd service..."
sudo cp "$DEPLOY_DIR/systemd/vfocusai.service" /etc/systemd/system/vfocusai.service

# Reload systemd
sudo systemctl daemon-reload

# Enable and start service
echo "🚀 Starting vFocusAI service..."
sudo systemctl enable vfocusai
sudo systemctl start vfocusai

# Wait for service to start
sleep 3

# Check service status
echo ""
echo "📊 Service Status:"
sudo systemctl status vfocusai --no-pager || true

# Configure firewall
echo ""
echo "🔥 Configuring firewall..."
sudo ufw allow 80/tcp comment 'HTTP for vFocusAI'
sudo ufw allow 443/tcp comment 'HTTPS for vFocusAI'
sudo ufw allow 22/tcp comment 'SSH'

# Enable firewall if not already enabled
sudo ufw --force enable || true

echo ""
echo "✅ Service configuration complete!"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎉 vFocusAI Deployment Successful!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📍 Access your application:"
echo "   Web Interface: http://$(hostname -I | awk '{print $1}')"
echo "   API Endpoint:  http://$(hostname -I | awk '{print $1}')/api"
echo ""
echo "🔐 Default Credentials:"
echo "   Username: admin"
echo "   Password: admin123"
echo ""
echo "📊 Useful Commands:"
echo "   Check backend:  sudo systemctl status vfocusai"
echo "   Check nginx:    sudo systemctl status nginx"
echo "   View logs:      sudo journalctl -u vfocusai -f"
echo "   Restart:        sudo systemctl restart vfocusai"
echo ""
echo "⚠️  IMPORTANT: Change default password after first login!"
echo ""
