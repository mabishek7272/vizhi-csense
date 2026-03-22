#!/bin/bash
set -e

echo "=== Deploying vFocusAI Backend ==="

# Navigate to project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$(dirname "$SCRIPT_DIR")")"

echo "📂 Project root: $PROJECT_ROOT"

# Create deployment directory
echo "📁 Creating deployment directory..."
sudo mkdir -p /opt/vfocusai/coreai
sudo chown -R $USER:$USER /opt/vfocusai

# Copy backend files
echo "📋 Copying backend files..."
rsync -av --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='venv' \
    --exclude='.venv' \
    --exclude='node_modules' \
    --exclude='flask_session' \
    --exclude='*.db' \
    "$PROJECT_ROOT/coreai/" /opt/vfocusai/coreai/

# Copy wsgi entry point
echo "📋 Copying wsgi.py..."
cp "$PROJECT_ROOT/wsgi.py" /opt/vfocusai/

# Create virtual environment
echo "🐍 Creating Python virtual environment..."
cd /opt/vfocusai
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install -r /opt/vfocusai/coreai/requirements.txt

# Install Gunicorn
pip install gunicorn

# Create necessary directories
echo "📁 Creating data directories..."
mkdir -p /opt/vfocusai/coreai/{suspects,suspect_embeddings,alerts,uploads,output,flask_session}

# Initialize database
echo "🗄️  Initializing database..."
cd /opt/vfocusai/coreai
if [ ! -f "vizhi.db" ]; then
    python init_db.py
    python seed_users.py
    echo "✅ Database initialized with default users"
else
    echo "⚠️  Database already exists, skipping initialization"
fi

# Set permissions
echo "🔒 Setting permissions..."
sudo chown -R www-data:www-data /opt/vfocusai
sudo chmod -R 755 /opt/vfocusai

echo ""
echo "✅ Backend deployment complete!"
echo ""
echo "Backend location: /opt/vfocusai/coreai"
echo "Virtual environment: /opt/vfocusai/venv"
echo "Database: /opt/vfocusai/coreai/vizhi.db"
