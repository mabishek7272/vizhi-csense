#!/bin/bash
# Quick fix for database initialization issue

echo "🔧 Fixing database initialization..."

# Go to the parent directory (root of the application)
cd /opt/vfocusai

# Activate virtual environment
source venv/bin/activate

# CRITICAL: Add the current directory to PYTHONPATH so 'coreai' module is found
export PYTHONPATH=$PYTHONPATH:/opt/vfocusai

echo "PYTHONPATH set to: $PYTHONPATH"

# Initialize database
echo "📊 Creating database tables..."
# Run as module or file, but with PYTHONPATH set, imports should work
python coreai/init_db.py

echo "👥 Seeding users..."
python coreai/seed_users.py

# Fix permissions again (since we ran as root/ubuntu, files might be owned by them)
echo "🔒 Fixing permissions..."
sudo chown -R www-data:www-data /opt/vfocusai/coreai/vizhi.db
sudo chown -R www-data:www-data /opt/vfocusai/coreai

echo ""
echo "✅ Database initialization complete!"
