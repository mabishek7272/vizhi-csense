# vFocusAI Deployment

Production deployment scripts and configuration for Ubuntu server.

## Quick Start

### One-Command Deployment

```bash
cd /home/acer/vizhi
./deploy/scripts/deploy_all.sh
```

This will:
1. ✅ Setup server dependencies
2. ✅ Deploy backend (Flask + AI)
3. ✅ Deploy frontend (React web interface)
4. ✅ Configure Nginx + systemd services
5. ✅ Setup firewall

### Manual Step-by-Step

```bash
# 1. Setup server
./deploy/scripts/setup_server.sh

# 2. Deploy backend
./deploy/scripts/deploy_backend.sh

# 3. Deploy frontend (optional - for web interface)
./deploy/scripts/deploy_frontend.sh

# 4. Configure services
./deploy/scripts/configure_services.sh
```

## Directory Structure

```
deploy/
├── scripts/
│   ├── deploy_all.sh          # Master deployment script
│   ├── setup_server.sh         # Server setup
│   ├── deploy_backend.sh       # Backend deployment
│   ├── deploy_frontend.sh      # Frontend deployment
│   └── configure_services.sh   # Service configuration
├── systemd/
│   └── vfocusai.service       # Systemd service file
└── nginx/
    └── vfocusai               # Nginx configuration
```

## Server Requirements

- **OS**: Ubuntu 20.04+ or Debian 11+
- **CPU**: 2+ cores (4 recommended)
- **RAM**: 4GB minimum (8GB recommended)
- **Storage**: 20GB+ free space
- **Network**: Static IP or domain name

## What Gets Deployed

### Backend (`/opt/vfocusai/coreai`)
- Flask API server
- AI model (InsightFace ArcFace)
- SQLite database
- Gunicorn WSGI server
- Systemd service

### Frontend (`/opt/vfocusai/coreai/static/dist`)
- React web interface
- Served via Nginx

### Services
- **vfocusai.service**: Backend API (port 5000)
- **nginx**: Reverse proxy (port 80/443)

## Configuration Files

### Gunicorn (`coreai/gunicorn_config.py`)
- 4 workers (matches CPU cores)
- 5-minute timeout for AI processing
- Logging to `/var/log/vfocusai/`

### Nginx (`/etc/nginx/sites-available/vfocusai`)
- Reverse proxy to Gunicorn
- Static file serving
- Video streaming optimization
- Gzip compression

### Systemd (`/etc/systemd/system/vfocusai.service`)
- Auto-restart on failure
- Resource limits (6GB RAM, 350% CPU)
- Logging to journald

## Post-Deployment

### Access Application

```bash
# Get server IP
hostname -I

# Access web interface
http://YOUR_SERVER_IP

# API endpoint
http://YOUR_SERVER_IP/api
```

### Default Credentials

- **Username**: `admin`
- **Password**: `admin123`

⚠️ **Change these immediately after first login!**

### Manage Services

```bash
# Check status
sudo systemctl status vfocusai
sudo systemctl status nginx

# View logs
sudo journalctl -u vfocusai -f
tail -f /var/log/vfocusai/error.log

# Restart services
sudo systemctl restart vfocusai
sudo systemctl restart nginx

# Stop services
sudo systemctl stop vfocusai
```

## Mobile App Configuration

After deployment, update mobile app API endpoint:

**File**: `vfocusai/src/services/api.ts`

```typescript
const api = axios.create({
    baseURL: 'http://YOUR_SERVER_IP/api',
});
```

Then rebuild APK:

```bash
cd vfocusai
npm run build
npx cap sync
cd android
./gradlew assembleDebug
```

## Troubleshooting

### Backend won't start

```bash
# Check logs
sudo journalctl -u vfocusai -n 50

# Check if port 5000 is in use
sudo lsof -i :5000

# Test manually
cd /opt/vfocusai/coreai
source ../venv/bin/activate
python app.py
```

### Nginx errors

```bash
# Test configuration
sudo nginx -t

# Check error log
sudo tail -f /var/log/nginx/vfocusai_error.log

# Restart nginx
sudo systemctl restart nginx
```

### AI model not loading

```bash
# Check if model files exist
ls -lh ~/.insightface/models/buffalo_l/

# Check RAM usage
free -h

# Reduce workers if low memory
# Edit: /opt/vfocusai/coreai/gunicorn_config.py
# Change: workers = 2
```

## Security Hardening

### Enable HTTPS (Let's Encrypt)

```bash
# Install certbot
sudo apt install certbot python3-certbot-nginx

# Get certificate (requires domain name)
sudo certbot --nginx -d yourdomain.com

# Auto-renewal
sudo systemctl enable certbot.timer
```

### Change Secret Keys

Edit `/opt/vfocusai/coreai/app.py`:

```python
app.config['SECRET_KEY'] = 'your-random-secret-key-here'
```

Generate random key:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

### Firewall Rules

```bash
# Check firewall status
sudo ufw status

# Allow only necessary ports
sudo ufw default deny incoming
sudo ufw allow 22/tcp   # SSH
sudo ufw allow 80/tcp   # HTTP
sudo ufw allow 443/tcp  # HTTPS
sudo ufw enable
```

## Backup & Restore

### Backup

```bash
# Create backup directory
mkdir -p ~/vfocusai-backup

# Backup database
cp /opt/vfocusai/coreai/vizhi.db ~/vfocusai-backup/

# Backup data
tar -czf ~/vfocusai-backup/data-$(date +%Y%m%d).tar.gz \
    /opt/vfocusai/coreai/suspects \
    /opt/vfocusai/coreai/alerts \
    /opt/vfocusai/coreai/suspect_embeddings
```

### Restore

```bash
# Stop service
sudo systemctl stop vfocusai

# Restore database
cp ~/vfocusai-backup/vizhi.db /opt/vfocusai/coreai/

# Restore data
tar -xzf ~/vfocusai-backup/data-YYYYMMDD.tar.gz -C /

# Fix permissions
sudo chown -R www-data:www-data /opt/vfocusai

# Start service
sudo systemctl start vfocusai
```

## Performance Monitoring

```bash
# CPU and memory usage
htop

# Disk usage
df -h

# Network usage
sudo nethogs

# Service resource usage
systemctl status vfocusai

# Database size
du -sh /opt/vfocusai/coreai/vizhi.db
```

## Updating

```bash
# Pull latest code
cd ~/vizhi
git pull

# Redeploy
./deploy/scripts/deploy_all.sh

# Or just backend
./deploy/scripts/deploy_backend.sh
sudo systemctl restart vfocusai
```

## Uninstall

```bash
# Stop services
sudo systemctl stop vfocusai
sudo systemctl disable vfocusai

# Remove files
sudo rm -rf /opt/vfocusai
sudo rm /etc/systemd/system/vfocusai.service
sudo rm /etc/nginx/sites-enabled/vfocusai
sudo rm /etc/nginx/sites-available/vfocusai

# Reload services
sudo systemctl daemon-reload
sudo systemctl restart nginx
```
