#!/bin/bash
# Master deployment script for vFocusAI with WebSocket streaming
# Deploys to /opt/projects/vizhi/ on Ubuntu server

set -e  # Exit on error

echo "🚀 vFocusAI Deployment Script"
echo "=============================="
echo ""

# Configuration
PROJECT_ROOT="/opt/projects/vizhi"
APP_DIR="$PROJECT_ROOT/app"
VENV_DIR="$PROJECT_ROOT/venv"
DATA_DIR="$PROJECT_ROOT/data"
CONFIG_DIR="$PROJECT_ROOT/config"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Helper functions
log_info() {
    echo -e "${GREEN}✓${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}⚠${NC} $1"
}

log_error() {
    echo -e "${RED}✗${NC} $1"
}

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    log_error "Please run as root (use sudo)"
    exit 1
fi

echo "Step 1: Creating directory structure..."
mkdir -p "$PROJECT_ROOT"/{app,venv,data,config}
mkdir -p "$DATA_DIR"/{database,logs,uploads,backups}
log_info "Directory structure created"

echo ""
echo "Step 2: Installing system dependencies..."
apt update
apt install -y python3 python3-pip python3-venv nginx ffmpeg \
    build-essential cmake pkg-config \
    libopencv-dev libgl1-mesa-glx libglib2.0-0 \
    git ufw certbot python3-certbot-nginx
log_info "System dependencies installed"

echo ""
echo "Step 3: Setting up Python virtual environment..."
if [ ! -d "$VENV_DIR" ]; then
    python3 -m venv "$VENV_DIR"
    log_info "Virtual environment created"
else
    log_warn "Virtual environment already exists"
fi

source "$VENV_DIR/bin/activate"
pip install --upgrade pip
log_info "Virtual environment ready"

echo ""
echo "Step 4: Copying application files..."
# This assumes the script is run from the project root
if [ -d "coreai" ]; then
    cp -r coreai "$APP_DIR/"
    cp -r deploy "$APP_DIR/"
    [ -d "migrations" ] && cp -r migrations "$APP_DIR/"
    [ -d "suspects" ] && cp -r suspects "$APP_DIR/coreai/"
    log_info "Application files copied"
else
    log_error "Cannot find coreai directory. Run this script from project root."
    exit 1
fi

echo ""
echo "Step 5: Installing Python dependencies..."
if [ -f "$APP_DIR/coreai/requirements.txt" ]; then
    pip install -r "$APP_DIR/coreai/requirements.txt"
    log_info "Python dependencies installed"
else
    log_error "requirements.txt not found"
    exit 1
fi

echo ""
echo "Step 6: Configuring database..."
if [ -f "vizhi.db" ]; then
    cp vizhi.db "$DATA_DIR/database/"
    log_info "Database copied"
else
    log_warn "No existing database found. Will create new one."
fi

# Set permissions
chown -R www-data:www-data "$PROJECT_ROOT"
chmod -R 755 "$APP_DIR"
chmod -R 775 "$DATA_DIR"
log_info "Permissions set"

echo ""
echo "Step 7: Generating configuration files..."
# Generate secret keys
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
WS_TOKEN_SECRET=$(python3 -c "import secrets; print(secrets.token_hex(32))")

# Create .env file
cat > "$CONFIG_DIR/.env" << EOF
# Flask Configuration
FLASK_ENV=production
SECRET_KEY=$SECRET_KEY

# Paths
DATABASE_PATH=$DATA_DIR/database/vizhi.db
SUSPECTS_DIR=$APP_DIR/coreai/suspects
EMBEDDINGS_DIR=$APP_DIR/coreai/suspect_embeddings
LOG_DIR=$DATA_DIR/logs

# WebSocket Configuration
WS_TOKEN_SECRET=$WS_TOKEN_SECRET
WS_MAX_CLIENTS=30
WS_FRAME_QUEUE_SIZE=10

# Performance
FACE_DETECTION_FPS_TARGET=10
WORKER_COUNT=2
EOF

log_info "Configuration files created"

echo ""
echo "Step 8: Configuring Nginx..."
cp "$APP_DIR/deploy/nginx/vfocusai" /etc/nginx/sites-available/
# Update paths in nginx config
sed -i "s|/opt/vfocusai|$PROJECT_ROOT/app|g" /etc/nginx/sites-available/vfocusai
ln -sf /etc/nginx/sites-available/vfocusai /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t
log_info "Nginx configured"

echo ""
echo "Step 9: Configuring systemd services..."
cp "$APP_DIR/deploy/systemd/vfocusai.service" /etc/systemd/system/
cp "$APP_DIR/deploy/systemd/vfocusai-streaming.service" /etc/systemd/system/
cp "$APP_DIR/deploy/systemd/vfocusai-worker.service" /etc/systemd/system/

systemctl daemon-reload
systemctl enable vfocusai vfocusai-streaming vfocusai-worker nginx
log_info "Systemd services configured"

echo ""
echo "Step 10: Configuring firewall..."
ufw --force enable
ufw default deny incoming
ufw default allow outgoing
ufw allow 18755/tcp  # SSH (custom port)
ufw allow 80/tcp     # HTTP
ufw allow 443/tcp    # HTTPS
log_info "Firewall configured"

echo ""
echo "Step 11: Starting services..."
systemctl restart nginx
systemctl start vfocusai
systemctl start vfocusai-streaming
systemctl start vfocusai-worker
log_info "Services started"

echo ""
echo "=============================="
echo "✅ Deployment Complete!"
echo "=============================="
echo ""
echo "📊 Service Status:"
systemctl status vfocusai --no-pager -l | head -3
systemctl status vfocusai-streaming --no-pager -l | head -3
systemctl status vfocusai-worker --no-pager -l | head -3
systemctl status nginx --no-pager -l | head -3

echo ""
echo "🌐 Access your application:"
echo "   HTTP:  http://$(hostname -I | awk '{print $1}')"
echo "   HTTPS: https://$(hostname -I | awk '{print $1}') (after SSL setup)"
echo ""
echo "🔐 Default credentials:"
echo "   Username: admin"
echo "   Password: admin123"
echo "   ⚠️  CHANGE THESE IMMEDIATELY!"
echo ""
echo "📝 Next steps:"
echo "   1. Change default admin password"
echo "   2. Set up SSL: sudo certbot --nginx"
echo "   3. Deploy client agents to camera devices"
echo "   4. Test WebSocket streaming"
echo ""
echo "📖 Logs:"
echo "   Flask:     sudo journalctl -u vfocusai -f"
echo "   Streaming: sudo journalctl -u vfocusai-streaming -f"
echo "   Worker:    sudo journalctl -u vfocusai-worker -f"
echo "   Nginx:     tail -f $DATA_DIR/logs/nginx_error.log"
echo ""
