"""
Python Client for Streaming Camera to vFocusAI Server
Captures webcam frames and pushes them via WebSocket
"""

import cv2
import asyncio
import websockets
import time
import argparse
import sys
import numpy as np
import ssl
import jwt

# Configuration
DEFAULT_SERVER_URL = "ws://103.118.158.161/ws/stream"  # Use ws:// until SSL is set up
DEFAULT_TOKEN = "CHANGE_ME"
DEFAULT_FPS = 15  # 720p HD quality - optimal for RTSP stability
DEFAULT_JPEG_QUALITY = 92  # High quality encoding
DEFAULT_RESOLUTION = (1280, 720)  # 720p HD resolution - balanced quality/bandwidth


class StreamClient:
    """WebSocket camera streaming client"""
    
    def __init__(self, server_url: str, token: str, fps: int = 8, 
                 jpeg_quality: int = 75, resolution: tuple = (640, 480),
                 camera_index: int = 0, video_file: str = None):
        """
        Initialize streaming client
        
        Args:
            server_url: WebSocket server URL (ws:// or wss://)
            token: Authentication token
            fps: Target frames per second
            jpeg_quality: JPEG compression quality (0-100)
            resolution: Frame resolution (width, height)
            camera_index: Camera device index (0 for default webcam)
            video_file: Path to video file (optional)
        """
        self.server_url = server_url
        self.token = token
        self.fps = fps
        self.jpeg_quality = jpeg_quality
        self.resolution = resolution
        self.camera_index = camera_index
        self.video_file = video_file
        
        self.cap = None
        self.frames_sent = 0
        self.frames_dropped = 0
        self.mock_mode = False
        self.client_id = None
    
    def decode_token(self):
        """Decode JWT token to extract client_id"""
        try:
            payload = jwt.decode(self.token, options={"verify_signature": False})
            self.client_id = payload.get('client_id', 'unknown')
            return payload
        except Exception as e:
            print(f"⚠️  Could not decode token: {e}")
            return None
    
    def init_camera(self):
        """Initialize camera capture or mock stream"""
        if self.video_file:
            print(f"🎬 Opening video file: {self.video_file}")
            self.cap = cv2.VideoCapture(self.video_file)
        else:
            print(f"📷 Initializing camera {self.camera_index}...")
            # Try to open camera with V4L2 backend preferred on Linux
            self.cap = cv2.VideoCapture(self.camera_index)
        
        if not self.cap or not self.cap.isOpened():
            if self.video_file:
                 raise RuntimeError(f"Failed to open video file {self.video_file}")
            
            print(f"⚠️  Camera {self.camera_index} not found. Switching to MOCK MODE.")
            self.mock_mode = True
            return

        # Set camera properties if not a file
        if not self.video_file:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
        
        print(f"✅ Source initialized: {self.resolution[0]}x{self.resolution[1]} @ {self.fps} FPS")
    
    def get_frame(self):
        """Capture frame from camera, file or mock generator"""
        if self.mock_mode:
            # Generate a noisy frame with timestamp
            frame = np.zeros((self.resolution[1], self.resolution[0], 3), dtype=np.uint8)
            # Add random noise
            noise = np.random.randint(0, 256, (self.resolution[1], self.resolution[0], 3), dtype=np.uint8)
            frame = cv2.addWeighted(frame, 0.5, noise, 0.5, 0)
            
            # Add text
            cv2.putText(frame, f"MOCK CAMERA - {time.strftime('%H:%M:%S')}", 
                       (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            cv2.circle(frame, (self.resolution[0]//2, self.resolution[1]//2), 
                      int(50 + 20 * np.sin(time.time()*5)), (0, 0, 255), -1)
            return True, frame
            
        ret, frame = self.cap.read()
        
        # Loop video file if end reached
        if not ret and self.video_file:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = self.cap.read()
            
        return ret, frame

    def cleanup(self):
        """Release camera resources"""
        if self.cap:
            self.cap.release()
            print("📷 Camera released")
    
    async def stream(self):
        """Main streaming loop"""
        self.init_camera()
        
        # Decode token to get client_id
        self.decode_token()
        
        headers = {
            "Authorization": f"Bearer {self.token}"
        }
        
        print(f"🔗 Connecting to {self.server_url}...")
        
        # SSL Context for self-signed certs (if any)
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE

        # Append token to URL to avoid header compatibility issues
        connect_url = f"{self.server_url}?token={self.token}"
        
        try:
            async with websockets.connect(
                connect_url,
                # extra_headers=headers,  <-- REMOVED TO FIX WINDOWS BUG
                ssl=ssl_context if 'wss://' in self.server_url else None,
                max_size=2**20,
                ping_interval=20,
                ping_timeout=10
            ) as ws:
                print("✅ Connected to server")
                if self.client_id:
                    # Convert WebSocket URL to HTTP for video feed
                    video_server = self.server_url.replace('ws://', 'http://').replace('wss://', 'https://').split('/ws/')[0]
                    print(f"🆔 Client ID: {self.client_id}")
                    print(f"🔗 Video Feed: {video_server}/api/monitoring/video_feed/{self.client_id}")
                print(f"📡 Streaming at {self.fps} FPS, JPEG quality {self.jpeg_quality}%")
                print("Press Ctrl+C to stop\n")
                
                frame_interval = 1.0 / self.fps
                
                while True:
                    start_time = time.time()
                    
                    # Capture frame
                    ret, frame = self.get_frame()
                    if not ret:
                        self.frames_dropped += 1
                        continue
                    
                    # Resize frame
                    frame = cv2.resize(frame, self.resolution)
                    
                    # Encode to JPEG
                    encode_start = time.time()
                    success, buffer = cv2.imencode(
                        ".jpg", frame,
                        [int(cv2.IMWRITE_JPEG_QUALITY), self.jpeg_quality]
                    )
                    
                    if not success:
                        self.frames_dropped += 1
                        continue
                    
                    # Send frame
                    await ws.send(buffer.tobytes())
                    self.frames_sent += 1
                    
                    # Log stats every 100 frames
                    if self.frames_sent % 100 == 0:
                        print(f"📊 Frames sent: {self.frames_sent}")
                    
                    # Rate limiting
                    elapsed = time.time() - start_time
                    sleep_time = max(0, frame_interval - elapsed)
                    if sleep_time > 0:
                        await asyncio.sleep(sleep_time)
        
        except websockets.exceptions.InvalidStatusCode as e:
            print(f"❌ Connection failed: {e}")
            if e.status_code == 403:
                print("   Error: Invalid Token!")
            raise  # Re-raise to trigger reconnection
        except KeyboardInterrupt:
            print("\n⏹️  Streaming stopped by user")
            raise  # Re-raise to exit cleanly
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
            raise  # Re-raise to trigger reconnection
        finally:
            print(f"\n📊 Session stats: {self.frames_sent} frames sent, {self.frames_dropped} dropped")
    
    async def stream_with_reconnect(self, reconnect_delay: int = 5):
        """Wrapper for stream() with automatic reconnection"""
        while True:
            try:
                await self.stream()
                # If stream exits normally, break
                break
            except KeyboardInterrupt:
                print("\n⏹️  Streaming stopped by user")
                self.cleanup()
                break
            except Exception as e:
                print(f"\n🔄 Connection lost. Reconnecting in {reconnect_delay} seconds...")
                await asyncio.sleep(reconnect_delay)
                # Reset frame counters for new session
                self.frames_sent = 0
                self.frames_dropped = 0


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="vFocusAI Camera Streaming Client")
    parser.add_argument("--server", default=DEFAULT_SERVER_URL, 
                       help="WebSocket server URL (default: %(default)s)")
    parser.add_argument("--token", default=DEFAULT_TOKEN,
                       help="Authentication token")
    parser.add_argument("--fps", type=int, default=DEFAULT_FPS,
                       help="Target FPS (default: %(default)s)")
    parser.add_argument("--quality", type=int, default=DEFAULT_JPEG_QUALITY,
                       help="JPEG quality 0-100 (default: %(default)s)")
    parser.add_argument("--width", type=int, default=DEFAULT_RESOLUTION[0],
                       help="Frame width (default: %(default)s)")
    parser.add_argument("--height", type=int, default=DEFAULT_RESOLUTION[1],
                       help="Frame height (default: %(default)s)")
    parser.add_argument("--source", type=str, default="0",
                       help="Camera source (0 for webcam, or rtsp://... / http://...)")
    parser.add_argument("--file", type=str, default=None,
                       help="Video file path (optional)")
    
    args = parser.parse_args()
    
    # Validation & Interactive Mode
    token = args.token
    if token == DEFAULT_TOKEN:
        print("\n" + "="*50)
        print("  vFocusAI Agent - Setup")
        print("="*50)
        
        # Ask for Token
        print("1. Enter your Device Token (from Dashboard):")
        try:
            token = input("> ").strip()
        except EOFError: pass
            
        if not token:
            print("❌ No token provided. Exiting...")
            sys.sleep(3)
            sys.exit(1)

        # Ask for Camera Source
        if args.source == "0":
            print("\n2. Enter Camera Source:")
            print("   - Type '0' for USB Webcam")
            print("   - Type 'rtsp://...' for CCTV")
            print("   - Type 'http://...' for IP Camera")
            try:
                src_input = input(f"> [Default: 0] ").strip()
                if src_input:
                    args.source = src_input
            except EOFError: pass

    # Parse source (int for webcam, str for URL)
    camera_source = int(args.source) if args.source.isdigit() else args.source
            
    # Create and run client
    client = StreamClient(
        server_url=args.server,
        token=token,
        fps=args.fps,
        jpeg_quality=args.quality,
        resolution=(args.width, args.height),
        camera_index=camera_source,
        video_file=args.file
    )
    
    try:
        asyncio.run(client.stream_with_reconnect())
    except KeyboardInterrupt:
        print("\nExiting...")
        sys.exit(0)


if __name__ == "__main__":
    main()
