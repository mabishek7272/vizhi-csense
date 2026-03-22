"""
Face Detection Worker for WebSocket Streaming
Consumes frames from queue and processes them using existing face detection logic
"""

import asyncio
import sys
import os
import logging
from datetime import datetime

# Add parent directory to path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from coreai.cctv_tracker3 import LiveMatcher
from .frame_queue import get_frame_queue

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FaceDetectionWorker:
    """Async worker for processing frames from WebSocket streams"""
    
    def __init__(self):
        """Initialize the face detection worker"""
        logger.info("Initializing Face Detection Worker...")
        
        try:
            self.matcher = LiveMatcher()
            logger.info(f"✅ Face matcher initialized with {len(self.matcher.suspect_db)} suspects")
        except Exception as e:
            logger.error(f"❌ Failed to initialize face matcher: {str(e)}")
            raise
        
        self.frames_processed = 0
        self.alerts_generated = 0
    
    async def process_frame(self, frame_data: dict):
        """
        Process a single frame
        
        Args:
            frame_data: Dict containing frame, client_id, and timestamp
        """
        frame = frame_data['frame']
        client_id = frame_data['client_id']
        timestamp = frame_data['timestamp']
        
        try:
            # Process frame using existing LiveMatcher logic
            processed_frame, alerts = self.matcher.process_frame(frame)
            
            self.frames_processed += 1
            
            if alerts:
                self.alerts_generated += len(alerts)
                logger.info(f"🚨 ALERT from {client_id}: {len(alerts)} suspect(s) detected")
                
                for alert in alerts:
                    logger.info(f"  - Suspect: {alert.get('suspect', 'Unknown')}, "
                              f"Confidence: {alert.get('confidence', 0):.2f}")
            
            # Log progress every 50 frames (faster feedback)
            if self.frames_processed % 50 == 0:
                logger.info(f"📊 Stats: {self.frames_processed} frames processed, "
                          f"{self.alerts_generated} alerts generated")
        
        except Exception as e:
            logger.error(f"Error processing frame from {client_id}: {str(e)}")
    
    async def run(self):
        """Main worker loop - OPTIMIZED FOR SPEED"""
        logger.info("🚀 Face Detection Worker started (FAST MODE)")
        
        queue = get_frame_queue()
        frame_counter = 0
        
        while True:
            try:
                # Get frame from queue with short timeout
                try:
                    frame_data = await asyncio.wait_for(queue.get(), timeout=0.1)
                    frame_counter += 1
                    
                    # SPEED OPTIMIZATION: Process only every 5th frame
                    # This reduces lag from 12s to ~1s while maintaining detection
                    if frame_counter % 5 != 0:
                        queue.task_done()
                        continue
                    
                    # If queue is backed up, drain to latest frame
                    while queue.qsize() > 2:
                        # Skip old frames, process only the latest
                        queue.task_done()
                        try:
                            frame_data = await asyncio.wait_for(queue.get(), timeout=0.01)
                            frame_counter += 1
                        except asyncio.TimeoutError:
                            break
                    
                    # Process this frame
                    await self.process_frame(frame_data)
                    queue.task_done()
                    
                except asyncio.TimeoutError:
                    # No frames available
                    continue
            
            except Exception as e:
                logger.error(f"Worker error: {str(e)}")
                # Continue immediately for fast recovery


async def main():
    """Main entry point"""
    try:
        worker = FaceDetectionWorker()
        await worker.run()
    except KeyboardInterrupt:
        logger.info("Worker stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
