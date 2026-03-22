"""
Shared frame queue for WebSocket streaming
Provides async queue for distributing frames to workers
"""

import asyncio
from typing import Optional
import numpy as np

# Global frame queue (shared between WebSocket server and workers)
FRAME_QUEUE: Optional[asyncio.Queue] = None
MAX_QUEUE_SIZE = 10  # Back-pressure control


def get_frame_queue() -> asyncio.Queue:
    """Get or create the global frame queue"""
    global FRAME_QUEUE
    if FRAME_QUEUE is None:
        FRAME_QUEUE = asyncio.Queue(maxsize=MAX_QUEUE_SIZE)
    return FRAME_QUEUE


async def put_frame(frame: np.ndarray, client_id: str) -> bool:
    """
    Put a frame in the queue (non-blocking)
    Returns True if frame was queued, False if dropped
    """
    queue = get_frame_queue()
    
    if queue.full():
        # Drop frame if queue is full (back-pressure)
        return False
    
    await queue.put({
        'frame': frame,
        'client_id': client_id,
        'timestamp': asyncio.get_event_loop().time()
    })
    return True


async def get_frame() -> dict:
    """Get a frame from the queue (blocking)"""
    queue = get_frame_queue()
    return await queue.get()


def queue_size() -> int:
    """Get current queue size"""
    queue = get_frame_queue()
    return queue.qsize()
