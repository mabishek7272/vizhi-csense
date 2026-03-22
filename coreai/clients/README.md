# vFocusAI Camera Streaming Client

Python client for streaming camera frames to vFocusAI server via WebSocket.

## Features

- ✅ Works behind NAT (reverse-push architecture)
- ✅ Automatic reconnection
- ✅ Configurable FPS and quality
- ✅ Token-based authentication
- ✅ Low latency (~300-800ms)

## Requirements

```bash
pip install opencv-python websockets
```

## Getting a Token

1. Login to vFocusAI web interface
2. Go to Configuration → Streaming
3. Click "Generate Client Token"
4. Copy the token

## Usage

### Basic Usage

```bash
python stream_client.py --server wss://YOUR_SERVER_IP/ws/stream --token YOUR_TOKEN
```

### Advanced Options

```bash
python stream_client.py \
  --server wss://103.118.158.161/ws/stream \
  --token eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9... \
  --fps 10 \
  --quality 80 \
  --width 640 \
  --height 480 \
  --camera 0
```

### Parameters

- `--server`: WebSocket server URL (ws:// for local, wss:// for production)
- `--token`: Authentication token from server
- `--fps`: Target frames per second (default: 8, recommended: 5-10)
- `--quality`: JPEG compression quality 0-100 (default: 75)
- `--width`: Frame width in pixels (default: 640)
- `--height`: Frame height in pixels (default: 480)
- `--camera`: Camera device index (default: 0 for primary webcam)

## Running as a Service (Linux)

Create systemd service file: `/etc/systemd/system/vfocusai-client.service`

```ini
[Unit]
Description=vFocusAI Camera Streaming Client
After=network.target

[Service]
Type=simple
User=YOUR_USERNAME
WorkingDirectory=/path/to/clients
ExecStart=/usr/bin/python3 stream_client.py \
    --server wss://103.118.158.161/ws/stream \
    --token YOUR_TOKEN \
    --fps 8
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl enable vfocusai-client
sudo systemctl start vfocusai-client
sudo systemctl status vfocusai-client
```

## Troubleshooting

### Connection Failed

- Check server URL (should start with `ws://` or `wss://`)
- Verify token is valid and not expired
- Ensure server is running and accessible

### Camera Not Found

```bash
# List available cameras
ls /dev/video*

# Try different camera index
python stream_client.py --camera 1
```

### High CPU Usage

- Reduce FPS: `--fps 5`
- Lower quality: `--quality 60`
- Reduce resolution: `--width 320 --height 240`

### Network Issues

- Check firewall allows outgoing WebSocket connections
- Verify server firewall allows port 443 (HTTPS/WSS)
- Test with local server first (`ws://localhost:8001/ws/stream`)

## Performance Tips

1. **FPS**: Start with 5-8 FPS, increase if server can handle it
2. **Quality**: 70-80% is good balance between quality and bandwidth
3. **Resolution**: 640x480 is optimal for face detection
4. **Network**: Stable connection is more important than high bandwidth

## Security Notes

- Always use `wss://` (secure WebSocket) in production
- Keep tokens secret (don't commit to git)
- Tokens expire after 24 hours by default
- Regenerate tokens if compromised
