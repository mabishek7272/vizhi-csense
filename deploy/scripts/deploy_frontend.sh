#!/bin/bash
set -e

echo "=== Deploying vFocusAI Web Interface ==="

# Navigate to project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$(dirname "$SCRIPT_DIR")")"

echo "📂 Project root: $PROJECT_ROOT"

# Build React web interface (coreai/client)
if [ -d "$PROJECT_ROOT/coreai/client" ]; then
    echo "🔨 Building web interface (coreai/client)..."
    cd "$PROJECT_ROOT/coreai/client"
    
    # Install dependencies
    npm install
    
    # Build for production
    npm run build
    
    # Copy to server static directory
    echo "📋 Copying web interface to server..."
    sudo mkdir -p /opt/vfocusai/coreai/static/dist
    sudo cp -r dist/* /opt/vfocusai/coreai/static/dist/
    
    echo "✅ Web interface deployed!"
else
    echo "⚠️  Web interface not found at $PROJECT_ROOT/coreai/client"
fi

# Set permissions
echo "🔒 Setting permissions..."
sudo chown -R www-data:www-data /opt/vfocusai/coreai/static

echo ""
echo "✅ Frontend deployment complete!"
echo ""
echo "Web interface location: /opt/vfocusai/coreai/static/dist"
