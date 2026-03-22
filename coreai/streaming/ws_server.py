"""
FastAPI WebSocket Server for Camera Streaming
Receives JPEG frames from clients and queues them for processing
"""

import asyncio
import cv2
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Header
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, Dict
import logging

from .frame_queue import put_frame, queue_size
from .auth import verify_stream_token, extract_token_from_header

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="vFocusAI WebSocket Streaming")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Active connections tracking
active_connections: Dict[str, WebSocket] = {}
connection_stats: Dict[str, dict] = {}



# Latest frame storage for MJPEG streaming
latest_frames: Dict[str, bytes] = {}  # client_id -> jpeg_bytes

@app.get("/")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "online",
        "service": "vFocusAI WebSocket Streaming",
        "version": "1.0.0",
        "active_connections": len(active_connections),
        "queue_size": queue_size()
    }


@app.get("/stats")
async def get_stats():
    """Get streaming statistics"""
    return {
        "active_connections": len(active_connections),
        "queue_size": queue_size(),
        "clients": [
            {
                "client_id": client_id,
                "camera_name": stats.get("camera_name", "Unknown"),
                "frames_received": stats.get("frames_received", 0),
                "frames_dropped": stats.get("frames_dropped", 0),
                "connected_at": stats.get("connected_at", "Unknown")
            }
            for client_id, stats in connection_stats.items()
        ]
    }


from fastapi.responses import StreamingResponse
import io

async def frame_generator(client_id: Optional[str] = None):
    """Yields MJPEG frames"""
    while True:
        # If client_id specified, get that specific camera, otherwise get any
        if client_id and client_id in latest_frames:
            frame_data = latest_frames[client_id]
        elif not client_id and latest_frames:
            # Get the first available stream
            frame_data = next(iter(latest_frames.values()))
        else:
            # Yield a black frame or wait
            await asyncio.sleep(0.1)
            continue
            
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_data + b'\r\n')
        await asyncio.sleep(0.04) # Limit to ~25 FPS

@app.get("/video_feed")
async def video_feed(client_id: Optional[str] = None):
    """MJPEG Video Feed endpoint compatibility"""
    return StreamingResponse(frame_generator(client_id), media_type="multipart/x-mixed-replace;boundary=frame")


@app.websocket("/ws/stream")
async def stream_endpoint(
    websocket: WebSocket,
    authorization: Optional[str] = Header(None),
    token: Optional[str] = None
):
    """
    WebSocket endpoint for receiving camera frames
    """
    
    # Extract and verify token (Header OR Query Param)
    auth_token = None
    
    if authorization:
        auth_token = extract_token_from_header(authorization)
    elif token:
        auth_token = token
        
    if not auth_token:
        logger.warning("Connection rejected: No token provided")
        # Note: We must accept() before closing with a custom reason in some frameworks, 
        # but in FastAPI/Starlette we can just close/deny.
        # However, to inspect query params, we might need scope access or just rely on args.
        await websocket.close(code=1008, reason="Authentication required")
        return
    
    payload = verify_stream_token(auth_token)
    if not payload:
        logger.warning("Connection rejected: Invalid token")
        await websocket.close(code=1008, reason="Invalid or expired token")
        return
    
    client_id = payload.get('client_id', 'unknown')
    camera_name = payload.get('camera_name', 'Unknown Camera')
    
    # Accept connection
    await websocket.accept()
    active_connections[client_id] = websocket
    
    # Initialize stats
    connection_stats[client_id] = {
        'camera_name': camera_name,
        'frames_received': 0,
        'frames_dropped': 0,
        'connected_at': asyncio.get_event_loop().time()
    }
    
    logger.info(f"✅ Client connected: {client_id} ({camera_name})")
    
    try:
        while True:
            # Receive binary frame data
            data = await websocket.receive_bytes()
            
            # Store for MJPEG streaming
            latest_frames[client_id] = data
            
            # Decode JPEG → NumPy array
            np_frame = np.frombuffer(data, np.uint8)
            frame = cv2.imdecode(np_frame, cv2.IMREAD_COLOR)
            
            if frame is None:
                logger.warning(f"Invalid frame from {client_id}")
                continue
            
            # Queue frame for processing (non-blocking)
            queued = await put_frame(frame, client_id)
            
            if queued:
                connection_stats[client_id]['frames_received'] += 1
            else:
                connection_stats[client_id]['frames_dropped'] += 1
                logger.debug(f"Frame dropped from {client_id} (queue full)")
            
            # Optional: Send acknowledgment
            # await websocket.send_json({"status": "received"})
    
    except WebSocketDisconnect:
        logger.info(f"❌ Client disconnected: {client_id}")
        if client_id in latest_frames:
            del latest_frames[client_id]
    except Exception as e:
        logger.error(f"Error with client {client_id}: {str(e)}")
    finally:
        # Cleanup
        if client_id in active_connections:
            del active_connections[client_id]
        if client_id in connection_stats:
            del connection_stats[client_id]
        if client_id in latest_frames:
            del latest_frames[client_id]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001)
