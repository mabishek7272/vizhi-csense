import threading
import cv2
import logging
import time
from coreai.cctv_tracker3 import LiveMatcher

logger = logging.getLogger(__name__)

# Global settings for RTSP stability
import os
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"

class StreamInstance:
    """Manages a single camera stream"""
    def __init__(self, config_id, url, name, app):
        self.config_id = config_id
        self.url = url
        self.name = name
        self.app = app # Flask app context source
        self.active = False
        self.thread = None
        self.lock = threading.Lock()
        self.raw_frame = None
        self.processed_frame = None
        self.matcher = LiveMatcher(camera_id=config_id, camera_name=name)
        self.stats = {'fps': 0, 'ai_fps': 0, 'width': 0, 'height': 0}
        self.capture_thread = None
        self.process_thread = None

    def start(self):
        if self.active: return
        self.active = True
        self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.process_thread = threading.Thread(target=self._process_loop, daemon=True)
        self.capture_thread.start()
        self.process_thread.start()
        logger.info(f"Started stream threads for: {self.name}")

    def stop(self):
        self.active = False
        if self.capture_thread: self.capture_thread.join(timeout=1.0)
        if self.process_thread: self.process_thread.join(timeout=1.0)

    def _capture_loop(self):
        """Thread 1: Greedily capture from camera"""
        src = 0 if self.url == '0' or self.url == 0 else self.url
        if str(src).isdigit(): src = int(src)
        
        backend = cv2.CAP_ANY
        if isinstance(src, str) and src.startswith("rtsp"):
            backend = cv2.CAP_FFMPEG
        
        cap = cv2.VideoCapture(src, backend)
        
        # Optimization: Buffer reduction and resolution capture
        if isinstance(src, str) and src.startswith("rtsp"):
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1) # Low latency
            
        self.stats['width'] = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.stats['height'] = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        logger.info(f"Stream {self.name} resolution: {self.stats['width']}x{self.stats['height']}")
        
        last_time = time.time()
        frames = 0
        missed_frames = 0
        
        while self.active:
            ret, frame = cap.read()
            if not ret:
                missed_frames += 1
                time.sleep(0.01)
                if missed_frames > 100:
                    logger.warn(f"Reconnecting {self.name}...")
                    cap.release()
                    cap = cv2.VideoCapture(src, backend)
                    missed_frames = 0
                continue
            
            missed_frames = 0
            with self.lock:
                self.raw_frame = frame.copy()
            
            frames += 1
            if time.time() - last_time > 1.0:
                self.stats['fps'] = frames
                frames = 0
                last_time = time.time()
        
        cap.release()

    def _process_loop(self):
        """Thread 2: Process latest raw frame with AI"""
        with self.app.app_context():
            last_time = time.time()
            ai_frames = 0
            
            while self.active:
                frame_to_process = None
                with self.lock:
                    if self.raw_frame is not None:
                        frame_to_process = self.raw_frame.copy()
                
                if frame_to_process is None:
                    time.sleep(0.01)
                    continue
                
                try:
                    processed = self.matcher.process_frame(frame_to_process)
                    with self.lock:
                        self.processed_frame = processed
                    
                    ai_frames += 1
                    if time.time() - last_time > 1.0:
                        self.stats['ai_fps'] = ai_frames
                        ai_frames = 0
                        last_time = time.time()
                except Exception as e:
                    logger.error(f"AI Error in {self.name}: {e}")
                    time.sleep(0.1)

class MultiStreamManager:
    """Singleton to manage multiple StreamInstances"""
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MultiStreamManager, cls).__new__(cls)
            cls._instance.streams = {} # { camera_id: StreamInstance }
        return cls._instance

    def add_stream(self, config_id, url, name):
        from flask import current_app
        app = current_app._get_current_object()
        
        if config_id in self.streams:
            self.streams[config_id].stop()
            
        stream = StreamInstance(config_id, url, name, app)
        self.streams[config_id] = stream
        stream.start()
        return True

    def remove_stream(self, config_id):
        if config_id in self.streams:
            self.streams[config_id].stop()
            del self.streams[config_id]
            return True
        return False

    def get_frame(self, config_id):
        # Allow default stream if possible, or handle generic
        stream = self.streams.get(config_id)
        if stream:
            with stream.lock:
                # Prioritize processed frame for AI view
                if stream.processed_frame is not None:
                    return stream.processed_frame.copy()
                elif stream.raw_frame is not None:
                    return stream.raw_frame.copy()
        return None
        
    def get_all_streams(self):
        return self.streams

# Global Instance
stream_manager = MultiStreamManager()
