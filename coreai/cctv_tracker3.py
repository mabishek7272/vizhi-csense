"""
CCTV Suspect Tracking System - Production-Ready
Optimized for CPU deployment with proper tracking and display
Refactored for Flask-SQLAlchemy Integration
"""

import cv2
import os
import numpy as np
import time
from datetime import datetime
import json
from collections import defaultdict
import sys
import threading

# InsightFace
from insightface.app import FaceAnalysis
import uuid

# Database Integration
from flask import current_app
# We use local imports inside functions/methods to avoid circular imports if necessary
# or rely on the fact that this module is imported after app setup.
from coreai.database import db
from coreai.models import Suspect, SuspectImage, Alert, CameraConfig

# ==================== CONFIGURATION ====================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SUSPECT_DIR = os.path.join(SCRIPT_DIR, "suspects")
EMBEDDING_DIR = os.path.join(SCRIPT_DIR, "suspect_embeddings")
ALERT_DIR = os.path.join(SCRIPT_DIR, "alerts")


MATCH_THRESHOLD = 0.35  # Relaxed for forensic searching (Offline)
# Tiered Thresholds for Live Matching
VIP_THRESHOLD = 0.85
SUSPECT_THRESHOLD = 0.80
UNKNOWN_THRESHOLD = 0.75

CONFIRM_FRAMES = 1      
MAX_TRACK_AGE = 30      
ALERT_COOLDOWN = 100    

# ==================== SPEED OPTIMIZATIONS ====================
FRAME_SKIP = 2          # Reduced skip for ultra-fast detection
SCALE = 0.4             # Slightly smaller for faster inference
MIN_FACE_AREA = 1000    
MAX_FACES = 5          

# ==================== GLOBAL MODEL ====================
print("[LOADING] Loading ArcFace model...")
os.environ['ORT_DISABLE_TELEMETRY'] = '1'
try:
    analysis_app = FaceAnalysis(name="buffalo_l")
    try:
        # Try GPU first
        try:
            analysis_app.prepare(ctx_id=0)
            print("[SUCCESS] Model loaded on GPU (CUDA)!", file=sys.stderr)
        except Exception as e:
            print(f"[WARN] GPU Init failed ({e}), falling back to CPU...", file=sys.stderr)
            analysis_app.prepare(ctx_id=-1)
            print("[SUCCESS] Model loaded on CPU!", file=sys.stderr)
    except Exception as e:
        print(f"[ERROR] Model load failed entirely: {e}", file=sys.stderr)
        analysis_app = None
except Exception as e:
    print(f"[ERROR] Model failed: {e}")
    analysis_app = None

# Global lock for the shared AI model
model_lock = threading.Lock()

# ==================== ENROLLMENT ====================
class SuspectEnroller:
    def __init__(self):
        self.enrolled_count = 0
        os.makedirs(EMBEDDING_DIR, exist_ok=True)
    
    def enroll_all_suspects(self):
        """
        Scans SuspectImage records in DB, generates embeddings if missing.
        """
        print("[ENROLLMENT] Starting DB-synced enrollment...")
        
        # We need to access DB, assume we are in app context
        try:
            images = SuspectImage.query.all()
        except Exception as e:
            print(f"[ERROR] DB Query failed (ensure app context): {e}")
            return False

        processed = 0
        for img_record in images:
            # Check if embedding already exists
            if img_record.embedding_path and os.path.exists(img_record.embedding_path):
                continue
                
            # Generate embedding
            suspect = Suspect.query.get(img_record.suspect_id)
            if not suspect:
                continue
                
            print(f"[PROCESSING] {suspect.name} - {img_record.filename}")
            
            # Read image
            if not os.path.exists(img_record.file_path):
                print(f"   [WARN] File not found: {img_record.file_path}")
                continue
                
            img = cv2.imread(img_record.file_path)
            if img is None:
                continue
            
            # Detect
            faces = analysis_app.get(img)
            if not faces:
                print("   [WARN] No face detected")
                continue
            
            # Use largest face
            faces.sort(key=lambda x: (x.bbox[2]-x.bbox[0])*(x.bbox[3]-x.bbox[1]), reverse=True)
            embedding = faces[0].embedding
            
            # Save .npy
            emb_filename = f"{suspect.id}_{img_record.id}.npy"
            emb_path = os.path.join(EMBEDDING_DIR, emb_filename)
            np.save(emb_path, embedding)
            
            # Update DB
            img_record.embedding_path = emb_path
            db.session.commit()
            processed += 1
            
        print(f"[SUCCESS] Enrollment complete. Processed {processed} new images.")
        self.enrolled_count = processed
        print(f"[SUCCESS] Enrollment complete. Processed {processed} new images.")
        self.enrolled_count = processed
        return True

# ==================== UNKNOWN WATCHLIST ====================
class UnknownWatchlist:
    def __init__(self, similarity_threshold=0.75, ttl_hours=24):
        self.faces = {} # {id: {'embedding': emb, 'last_seen': ts, 'count': n, 'cameras': set()}}
        self.threshold = similarity_threshold
        self.ttl = ttl_hours * 3600
        
    def _cosine_similarity(self, emb1, emb2):
        return np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))

    def cleanup(self):
        now = time.time()
        expired = [uid for uid, data in self.faces.items() if (now - data['last_seen']) > self.ttl]
        for uid in expired:
            del self.faces[uid]

    def process_face(self, embedding, camera_id):
        """
        Check if unknown face exists.
        Returns: (unknown_id, is_recurring, seen_count)
        """
        self.cleanup()
        
        # Normalize
        embedding_norm = embedding / np.linalg.norm(embedding)
        
        best_sim = 0
        match_id = None
        
        for uid, data in self.faces.items():
            sim = self._cosine_similarity(embedding_norm, data['embedding'])
            if sim > best_sim:
                best_sim = sim
                match_id = uid
        
        if match_id and best_sim > self.threshold:
            # Recurring
            self.faces[match_id]['last_seen'] = time.time()
            self.faces[match_id]['count'] += 1
            self.faces[match_id]['cameras'].add(camera_id)
            return match_id, True, self.faces[match_id]['count']
        else:
            # New
            new_id = f"unknown_{uuid.uuid4().hex[:6]}"
            self.faces[new_id] = {
                'embedding': embedding_norm,
                'last_seen': time.time(),
                'count': 1,
                'cameras': {camera_id}
            }
            return new_id, False, 1

# ==================== LIVE MATCHING ====================
class LiveMatcher:
    def __init__(self, camera_id=None, camera_name="Unknown"):
        print(f"[DEBUG] LiveMatcher initializing...", file=sys.stderr)
        self.camera_id = camera_id
        self.camera_name = camera_name
        self.suspect_db = {} 
        self._load_suspects_from_db()
        
        # Identity Cache: {track_id: {'name': name, 'score': score, 'ttl': 30}}
        self.identity_cache = {}
        
        # Use our lightweight tracker
        from coreai.tracker import Tracker
        self.tracker = Tracker(max_age=30, min_hits=3, iou_threshold=0.3)
        self.alerted_tracks = set() # track_ids that have triggered alerts
        
        self.frame_count = 0
        self.alerts = []
        
        # Initialize Unknown Watchlist in-memory
        self.unknown_watchlist = UnknownWatchlist(similarity_threshold=0.78, ttl_hours=24)
        
        os.makedirs(ALERT_DIR, exist_ok=True)

    @property
    def tracks(self):
        """Compatibility shim for monitoring.py"""
        return self.tracker.trackers
        
    def _load_suspects_from_db(self):
        """Load embeddings from SuspectImage table"""
        try:
            suspects = Suspect.query.all()
            count = 0
            for s in suspects:
                self.suspect_db[s.id] = {
                    'name': s.name,
                    'category': s.category, # Load category
                    'embeddings': []
                }
                for img in s.images:
                    if img.embedding_path and os.path.exists(img.embedding_path):
                        try:
                            emb = np.load(img.embedding_path)
                            # Normalize
                            emb /= np.linalg.norm(emb)
                            self.suspect_db[s.id]['embeddings'].append(emb)
                            count += 1
                        except:
                            pass
            print(f"[INFO] Loaded {count} embeddings for {len(suspects)} suspects.")
        except Exception as e:
            print(f"[ERROR] Failed to load suspects from DB: {e}")
            
    def _compute_similarity(self, emb1, emb2):
        """Cosine similarity between two embeddings"""
        return np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))

    def _match_face(self, embedding):
        """Match against loaded DB embeddings"""
        if not self.suspect_db:
            print("[DEBUG] Suspect DB is empty!", file=sys.stderr)
            return None, 0.0, None, None

        embedding_norm = embedding / np.linalg.norm(embedding)
        
        # Priority Check: 1. VIP (Strict) -> 2. Suspect (Medium)
        
        best_vip_match = None
        best_vip_score = -1.0 # Allow negative scores
        
        best_suspect_match = None
        best_suspect_score = -1.0
        
        for s_id, data in self.suspect_db.items():
            category = data.get('category', 'suspect')
            
            for db_emb in data['embeddings']:
                score = np.dot(embedding_norm, db_emb)
                # print(f"[DEBUG] Compare vs {data['name']}: {score:.4f}", file=sys.stderr) 
                
                if category == 'vip':
                    if score > best_vip_score:
                        best_vip_score = score
                        best_vip_match = (data['name'], score, s_id, 'vip')
                else:
                    if score > best_suspect_score:
                        best_suspect_score = score
                        best_suspect_match = (data['name'], score, s_id, 'suspect')
        
        print(f"[DEBUG] Best: VIP={best_vip_score:.2f}, Suspect={best_suspect_score:.2f}", file=sys.stderr)

        # Decision Tree (Lowered for better angle/lighting tolerance)
        if best_vip_match and best_vip_score >= 0.55:  # Was 0.65
             return best_vip_match
             
        if best_suspect_match and best_suspect_score >= 0.50:  # Was 0.60
             return best_suspect_match

        # Debug Logging for Tuning
        if best_vip_match:
             print(f"[DEBUG] Rejected VIP Match: {best_vip_match[0]} ({best_vip_score:.2f}) < 0.55", file=sys.stderr)
        if best_suspect_match:
             print(f"[DEBUG] Rejected Suspect Match: {best_suspect_match[0]} ({best_suspect_score:.2f}) < 0.50", file=sys.stderr)
            
        return None, 0.0, None, None

    def _log_alert(self, suspect_name, similarity, track_id, face_img, suspect_id):
        """Log to SQLite Alert table"""
        timestamp = datetime.now()
        
        # Save image
        filename = f"ALERT_{suspect_name}_{timestamp.strftime('%Y%m%d_%H%M%S')}.jpg"
        filepath = os.path.join(ALERT_DIR, filename)
        cv2.imwrite(filepath, face_img)
        
        # DB Record
        try:
            alert = Alert(
                suspect_name=suspect_name,
                suspect_id=suspect_id,
                confidence=float(similarity),
                timestamp=timestamp,
                frame_image_path=filepath,
                camera_id=str(self.camera_id) if self.camera_id else self.camera_name,
                acknowledged=False
            )
            # Add type based on suspect vs vip logic in future schema if needed
            # For now, default all to danger or handle in UI based on name check
            db.session.add(alert)
            db.session.add(alert)
            db.session.commit()
            print(f"[DB] Alert saved for {suspect_name} on {self.camera_name}")
            
            self.alerts.append({
                'suspect': suspect_name,
                'confidence': similarity,
                'time': timestamp.strftime('%H:%M:%S'),
                'type': 'success' if similarity >= 0.65 else 'danger' # Heuristic for now
            })
            
        except Exception as e:
            print(f"[ERROR] Failed to save alert to DB: {e}")
            db.session.rollback()

    def process_frame(self, frame):
        """
        Optimized pipeline:
        1. Resize 640x480 (Strict constraint)
        2. Detection (YOLO/Buffalo)
        3. Tracking (ByteTrack/SORT Logic)
        4. Recognition (ArcFace - ONLY for new IDs)
        """
        self.frame_count += 1
        if self.frame_count % 30 == 0:
            print(f"[DEBUG] process_frame called (Frame {self.frame_count})", file=sys.stderr)

        # 1. ENFORCE RESOLUTION
        orig_h, orig_w = frame.shape[:2]
        target_w, target_h = 640, 480
        work_frame = cv2.resize(frame, (target_w, target_h))
        
        # 2. DETECTION
        with model_lock:
            # FaceAnalysis detects faces. We use this as our "YOLO-face"
            faces = analysis_app.get(work_frame)
            if self.frame_count % 10 == 0:
                 print(f"[DEBUG] Frame {self.frame_count}: Detected {len(faces)} faces", file=sys.stderr)
            
        detections = []
        face_map = {} # Map index to face object for recognition later
        
        for i, face in enumerate(faces):
            bbox = face.bbox.astype(int)
            score = face.det_score if hasattr(face, 'det_score') else 0.99
            detections.append([bbox[0], bbox[1], bbox[2], bbox[3], score])
            face_map[i] = face # We'll need the face object if we run recognition
            
        detections = np.array(detections)
        
        # 3. TRACKING
        tracks = self.tracker.update(detections)
        
        # 4. RECOGNITION (Conditional) -- Only for new/unknown tracks
        for track in tracks:
            track_id = int(track[4])
            x1, y1, x2, y2 = map(int, track[:4])
            
            # Check cache
            if track_id in self.identity_cache:
                identity = self.identity_cache[track_id]
                identity['ttl'] = 30 # Reset TTL
                name = identity['name']
                score = identity['score']
                s_id = identity['s_id']
            else:
                # NEW TRACK -> RUN RECOGNITION
                # We need the embedding. The tracker 'associated' this bbox with the detection.
                # However, our simple tracker doesn't return the detection index.
                # We can re-match the track bbox to the detection bbox to find the embedding.
                # Since we just ran the tracker, the track bbox should be very close to the detection.
                
                best_iou = 0
                best_face_idx = -1
                
                track_bbox = [x1, y1, x2, y2]
                
                # Find corresponding face object from detection step
                for idx, det in enumerate(detections):
                    det_bbox = det[:4]
                    # Simple IoU logic here locally to pair track back to face embedding
                    xx1 = max(x1, det_bbox[0])
                    yy1 = max(y1, det_bbox[1])
                    xx2 = min(x2, det_bbox[2])
                    yy2 = min(y2, det_bbox[3])
                    w = max(0, xx2 - xx1)
                    h = max(0, yy2 - yy1)
                    inter = w * h
                    union = ((x2-x1)*(y2-y1)) + ((det_bbox[2]-det_bbox[0])*(det_bbox[3]-det_bbox[1])) - inter
                    iou = inter / union if union > 0 else 0
                    
                    if iou > 0.5 and iou > best_iou:
                        best_iou = iou
                        best_face_idx = idx
                
                name = None
                score = 0
                s_id = None
                
                if best_face_idx != -1:
                    # Run Matching
                    face_obj = face_map[best_face_idx]
                    name, score, s_id, category = self._match_face(face_obj.embedding)
                    
                    if name:
                        print(f"[RECOGNITION] New Track {track_id} -> Identifed as {name} ({score:.2f})")
                        self.identity_cache[track_id] = {'name': name, 'score': score, 's_id': s_id, 'category': category, 'ttl': 30}
                    else:
                        self.identity_cache[track_id] = {'name': None, 'score': 0, 's_id': None, 'category': None, 'ttl': 30}
                        
                        # UNKNOWN WATCHLIST CHECK
                        # Only check if we are SURE it's not a known suspect (score < MATCH_THRESHOLD)
                        unknown_id, is_recurring, count = self.unknown_watchlist.process_face(
                            face_obj.embedding, 
                            self.camera_id or self.camera_name
                        )
                        
                        # Store unknown status in cache too
                        self.identity_cache[track_id]['unknown_id'] = unknown_id
                        self.identity_cache[track_id]['recurring'] = is_recurring
                        self.identity_cache[track_id]['seen_count'] = count
                        
                        if is_recurring and count >= 2:
                             print(f"[WATCHLIST] Recurring Unknown {unknown_id} seen {count} times")

                else:
                    # Track has no matching detection this frame (prediction phase), skip
                    continue

            # 5. VISUALIZATION & ALERTING
            # Scale bbox back to original frame size
            sx = orig_w / target_w
            sy = orig_h / target_h
            
            final_bbox = [
                int(x1 * sx),
                int(y1 * sy),
                int(x2 * sx),
                int(y2 * sy)
            ]
            
            if name:
                # Identification found
                category = self.identity_cache[track_id].get('category', 'suspect')
                
                if category == 'vip':
                    color = (0, 255, 0) # Green for VIP (Access Granted)
                else:
                    color = (0, 0, 255) # Red for Suspects (Alarm)
                    
                label = f"{name} ({score:.2f})"
                
                # Draw Box for Knowns
                cv2.rectangle(frame, (final_bbox[0], final_bbox[1]), (final_bbox[2], final_bbox[3]), color, 2)
                cv2.putText(frame, label, (final_bbox[0], final_bbox[1]-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                
                # Check Alert logic (Only for Suspects or VIP arrival logging)
                # User asked to alert for Suspects and recurring Unknowns
                # Check Alert logic (Suspects AND VIPs)
                if track_id not in self.alerted_tracks and (category == 'suspect' or category == 'vip'):
                     self.alerted_tracks.add(track_id)
                     face_img = frame[max(0, final_bbox[1]):final_bbox[3], max(0, final_bbox[0]):final_bbox[2]]
                     if face_img.size > 0:
                         self._log_alert(name, score, track_id, face_img, s_id)
            else:
                # Unknown Handling
                # Check if it is a recurring unknown from cache
                cached_unknown = self.identity_cache[track_id].get('recurring', False)
                count = self.identity_cache[track_id].get('seen_count', 1)
                
                if cached_unknown and count >= 2:
                    color = (0, 215, 255) # Gold/Yellow for Recurring Unknown
                    label = f"Check: {count}x"
                    
                    cv2.rectangle(frame, (final_bbox[0], final_bbox[1]), (final_bbox[2], final_bbox[3]), color, 2)
                    cv2.putText(frame, label, (final_bbox[0], final_bbox[1]-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

                    # Recurring Unknown Alert
                    if track_id not in self.alerted_tracks:
                        self.alerted_tracks.add(track_id)
                        face_img = frame[max(0, final_bbox[1]):final_bbox[3], max(0, final_bbox[0]):final_bbox[2]]
                        if face_img.size > 0:
                            self._log_alert("Recurring Unknown", 0.0, track_id, face_img, None)
                else:
                    # Normal Unknown -> Analyzing (Gray Box)
                    color = (200, 200, 200) # Gray
                    label = "Analyzing..."
                    cv2.rectangle(frame, (final_bbox[0], final_bbox[1]), (final_bbox[2], final_bbox[3]), color, 1)
                    cv2.putText(frame, label, (final_bbox[0], final_bbox[1]-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

        # Cleanup Cache
        expired_ids = []
        for tid, data in self.identity_cache.items():
            data['ttl'] -= 1
            if data['ttl'] <= 0:
                expired_ids.append(tid)
        for tid in expired_ids:
            del self.identity_cache[tid]
            if tid in self.alerted_tracks:
                self.alerted_tracks.remove(tid)
                
        return frame

    def search_frame(self, frame):
        """
        Detects faces in a single frame and matches them against the suspect database.
        Returns a list of dictionaries, each containing match details and bounding box.
        """
        results = []
        h, w = frame.shape[:2]
        small = cv2.resize(frame, (int(w*SCALE), int(h*SCALE)))

        with model_lock:
            faces = analysis_app.get(small)

        for face in faces:
            # Use unified matching logic
            match, score, suspect_id, category = self._match_face(face.embedding)
            
            if match:
                print(f"[FORENSIC MATCH] Found {match} ({category}) with score {score:.2f}", file=sys.stderr)
                bbox = (face.bbox / SCALE).astype(int)
                results.append({
                    "name": match,
                    "confidence": float(score),
                    "bbox": bbox.tolist(),
                    "suspect_id": suspect_id
                })
        
        return results
