from coreai.app import app
import asyncio
import threading
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def start_face_worker():
    """Start the face detection worker in background thread"""
    try:
        from coreai.streaming.face_worker import FaceDetectionWorker
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        worker = FaceDetectionWorker()
        logger.info("✅ Face Detection Worker started")
        loop.run_until_complete(worker.run())
    except Exception as e:
        logger.error(f"❌ Face Worker failed: {e}")

if __name__ == "__main__":
    # Start face worker in background thread
    worker_thread = threading.Thread(target=start_face_worker, daemon=True)
    worker_thread.start()
    
    app.run(host='0.0.0.0', port=5000, debug=True)

