#!/bin/bash
# Local test script for WebSocket streaming components
# Run this BEFORE deploying to server

set -e

echo "🧪 Testing WebSocket Streaming Components Locally"
echo "=================================================="
echo ""

# Check if in project root
if [ ! -d "coreai" ]; then
    echo "❌ Error: Run this script from project root"
    exit 1
fi

# Check if venv exists
if [ ! -d ".venv" ]; then
    echo "❌ Error: Virtual environment not found. Run: python3 -m venv .venv"
    exit 1
fi

echo "✓ Activating virtual environment..."
source .venv/bin/activate

echo "✓ Installing dependencies..."
pip install -q fastapi uvicorn websockets

echo ""
echo "📦 Testing imports..."
python3 << EOF
import sys
sys.path.insert(0, 'coreai')

try:
    from streaming import ws_server, face_worker, frame_queue, auth
    print("✓ All streaming modules import successfully")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

try:
    from cctv_tracker3 import LiveMatcher
    print("✓ Face detection module imports successfully")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

# Test token generation
from streaming.auth import generate_stream_token, verify_stream_token
token = generate_stream_token("test_client", "Test Camera")
payload = verify_stream_token(token)
if payload and payload['client_id'] == 'test_client':
    print("✓ JWT token generation and verification works")
else:
    print("❌ JWT token test failed")
    sys.exit(1)

print("")
print("✅ All component tests passed!")
EOF

if [ $? -eq 0 ]; then
    echo ""
    echo "=================================================="
    echo "✅ Local tests passed!"
    echo "=================================================="
    echo ""
    echo "Next steps:"
    echo "1. Review the deployment plan"
    echo "2. Transfer files to server"
    echo "3. Run deployment script on server"
    echo ""
else
    echo ""
    echo "❌ Tests failed. Fix errors before deploying."
    exit 1
fi
