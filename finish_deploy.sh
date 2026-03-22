#!/bin/bash
# Final configuration script
set -e

echo "🚀 Finishing deployment..."

# 1. Copy files
cd /tmp
sudo cp -r coreai deploy migrations /opt/projects/vizhi/app/
[ -d "suspects" ] && sudo cp -r suspects /opt/projects/vizhi/app/coreai/
[ -f "vizhi.db" ] && sudo cp vizhi.db /opt/projects/vizhi/data/database/
echo "✓ Files copied"

# 2. Install dependencies
sudo /opt/projects/vizhi/venv/bin/pip install -r /opt/projects/vizhi/app/coreai/requirements.txt
echo "✓ Dependencies installed"

# 3. Configure Nginx
sudo cp /opt/projects/vizhi/app/deploy/nginx/vfocusai /etc/nginx/sites-available/
sudo sed -i 's|/opt/vfocusai|/opt/projects/vizhi/app|g' /etc/nginx/sites-available/vfocusai
sudo ln -sf /etc/nginx/sites-available/vfocusai /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
echo "✓ Nginx configured"

# 4. Configure Systemd
sudo cp /opt/projects/vizhi/app/deploy/systemd/*.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable vfocusai vfocusai-streaming vfocusai-worker nginx
echo "✓ Services configured"

# 5. Set Permissions
sudo chown -R www-data:www-data /opt/projects/vizhi
sudo chmod -R 755 /opt/projects/vizhi/app
sudo chmod -R 775 /opt/projects/vizhi/data
echo "✓ Permissions set"

# 6. Start Services
sudo systemctl restart nginx
sudo systemctl start vfocusai vfocusai-streaming vfocusai-worker
echo "✓ Services started"

# 7. Status
echo "----------------------------------------"
echo "📊 Service Status:"
sudo systemctl status vfocusai vfocusai-streaming vfocusai-worker nginx --no-pager | grep "Active:"
echo "----------------------------------------"
echo "✅ DEPLOYMENT COMPLETE!"
echo "Access at: http://103.118.158.161"
