#!/bin/bash
echo "🚀 Starting file transfer to server..."
echo "You will be asked for the server password: v9BJKpley8tdFA"
echo ""

rsync -avz -e "ssh -p 18755" \
  --exclude='node_modules' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='.venv' \
  --exclude='.git' \
  --exclude='.idea' \
  --exclude='android' \
  --exclude='dist' \
  /home/acer/vizhi/ \
  ubuntu@103.118.158.161:~/vizhi/

echo ""
echo "✅ Transfer complete!"
