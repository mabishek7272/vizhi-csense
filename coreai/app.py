"""
Professional CCTV Suspect Detection System - Web Application
Flask backend with model integration
"""

from flask import Flask, render_template, request, jsonify, session, send_file, redirect, Response, send_from_directory
from flask_session import Session
from flask_cors import CORS
from functools import wraps
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
import sys
import os

# Add parent directory to path to allow 'coreai' package import
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)
    
import json
import numpy as np
import cv2
import threading
from datetime import datetime
from collections import defaultdict
import logging
# from cctv_tracker3 import LiveMatcher, SuspectEnroller # OLD
from coreai.cctv_tracker3 import LiveMatcher, SuspectEnroller # NEW

import io
from PIL import Image
import base64
import subprocess
from typing import Optional
from flask_migrate import Migrate
from coreai.database import db
from coreai.api.suspects import suspects_bp
from coreai.api.monitoring import monitoring_bp
from coreai.api.dashboard import dashboard_bp
from coreai.api.trace import trace_bp
from coreai.api.forensics import forensics_bp
from coreai.api.auth import auth_bp

# ==================== FLASK CONFIGURATION ====================
# Get script directory for absolute paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

SUSPECTS_DIR = os.path.join(SCRIPT_DIR, 'suspects')
SUSPECT_EMBEDDINGS_DIR = os.path.join(SCRIPT_DIR, 'suspect_embeddings')
ALERTS_FILE = os.path.join(SCRIPT_DIR, 'alerts.json')
CAMERA_CONFIG_FILE = os.path.join(SCRIPT_DIR, 'camera_config.json')

# SERVE FRONTEND FROM DIST
# SERVE FRONTEND FROM DIST
# Serve React build from coreai/client/dist
DIST_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'client', 'dist'))
app = Flask(__name__, static_folder=None)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_COOKIE_SAMESITE'] = 'None'  # Allow cross-origin
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True in production with HTTPS
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['UPLOAD_FOLDER'] = os.path.join(SCRIPT_DIR, 'uploads')
app.config['OUTPUT_FOLDER'] = os.path.join(SCRIPT_DIR, 'output')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size

Session(app)
# ENABLE CORS FOR ALL ROUTES (Permissive for Mobile App with Credentials)
CORS(app, resources={r"/*": {"origins": r".*"}}, supports_credentials=True)

# Initialize Database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(SCRIPT_DIR, '../vizhi.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)
Migrate(app, db)

# Register Blueprints
app.register_blueprint(suspects_bp, url_prefix='/api')
app.register_blueprint(monitoring_bp, url_prefix='/api/monitoring')
app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard') 
app.register_blueprint(forensics_bp, url_prefix='/api/forensics')
app.register_blueprint(trace_bp, url_prefix='/api/trace')

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

logger.info(f"[Startup] Python executable: {sys.executable}")

try:
    import imageio_ffmpeg  # type: ignore
    logger.info(f"[Startup] imageio_ffmpeg available; ffmpeg: {imageio_ffmpeg.get_ffmpeg_exe()}")
except Exception as e:
    logger.info(f"[Startup] imageio_ffmpeg not available: {e}")

# Create directories
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)
os.makedirs(SUSPECTS_DIR, exist_ok=True)
os.makedirs(SUSPECT_EMBEDDINGS_DIR, exist_ok=True)

def _is_allowed_image_filename(filename: str) -> bool:
    _, ext = os.path.splitext(filename)
    return ext.lower() in ALLOWED_IMAGE_EXTENSIONS

# ==================== GLOBAL STATE ====================
matcher_instance = None
stream_active = False
stream_config = {'camera_url': None, 'source_type': None}
current_frame = None
frame_lock = threading.Lock()

# ==================== AUTHENTICATION ====================
VALID_USERS = {
    'admin': 'admin123',
    'kg1.vizhi@amgi.com': 'Pass@12345',
    'kg2.vizhi@amgi.com': 'Pass@12345',
    'kg3.vizhi@amgi.com': 'Pass@12345'
}

USER_ROLES = {
    'admin': 'Super Admin',
    'kg1.vizhi@amgi.com': 'Super Admin',
    'kg2.vizhi@amgi.com': 'Admin',
    'kg3.vizhi@amgi.com': 'Elite'
}

# Simple Token for HTTP (Cookie-less) Auth
API_TOKEN = "vfocus_secret_token_12345"

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 1. Check Session (Web)
        if 'user' in session:
            return f(*args, **kwargs)
        
        # 2. Check Token (Mobile App)
        auth_header = request.headers.get('Authorization')
        if auth_header and API_TOKEN in auth_header:
            return f(*args, **kwargs)

        # For API requests, return JSON.
        if request.path.startswith('/api/') or request.path.startswith('/login') is False:
             return jsonify({'success': False, 'message': 'Unauthorized'}), 401
             
        return redirect('/')
    return decorated_function

@app.route('/')
def serve_react_app():
    return send_from_directory(DIST_DIR, 'index.html')

@app.route('/api/health')
def health_check():
    # DEBUG: Check if dist exists
    files = "Directory Not Found"
    if os.path.exists(DIST_DIR):
        files = str(os.listdir(DIST_DIR))
        
    return jsonify({
        "status": "online", 
        "message": "vFocusAI Server Ready",
        "version": "2.1.0",
        "debug_dist_dir": DIST_DIR,
        "debug_files": files
    })

# ==================== AUTHENTICATION ROUTES ====================
@app.route('/login', methods=['POST'])
@app.route('/api/auth/login', methods=['POST'])  # Add React-compatible route
def login():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    
    # DEBUG LOGGING TO FILE
    try:
        with open('login_debug.log', 'a') as f:
            f.write(f"LOGIN ATTEMPT: User='{username}' Pass='{password}'\n")
    except:
        pass
        
    # Check against VALID_USERS dict
    if username in VALID_USERS and VALID_USERS[username] == password:
        session['user'] = username
        try:
            with open('login_debug.log', 'a') as f:
                 f.write(f"SUCCESS: {username}\n")
        except:
            pass
        # Return Token for Mobile App
        user_role = USER_ROLES.get(username, 'User')
        return jsonify({
            'success': True, 
            'token': API_TOKEN,
            'user': {
                'username': username,
                'role': user_role
            }
        }), 200
    
    with open('/opt/vfocusai/login_debug.log', 'a') as f:
        f.write(f"FAILED: Expected '{VALID_USERS.get(username, 'NOT_FOUND')}'\n")
    
    return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
    
    return jsonify({'success': False, 'message': 'Invalid credentials'}), 401

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# ==================== DASHBOARD ROUTES ====================
@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/api/dashboard-stats')
@login_required
def get_dashboard_stats():
    """Get system statistics"""
    suspects_dir = SUSPECTS_DIR
    embeddings_dir = SUSPECT_EMBEDDINGS_DIR
    
    suspect_count = len([d for d in os.listdir(suspects_dir) 
                        if os.path.isdir(os.path.join(suspects_dir, d))]) if os.path.exists(suspects_dir) else 0
    
    enrolled_count = len([f for f in os.listdir(embeddings_dir) 
                         if f.endswith('.npy')]) if os.path.exists(embeddings_dir) else 0
    
    alerts = []
    if os.path.exists(ALERTS_FILE):
        with open(ALERTS_FILE, 'r') as f:
            alerts = json.load(f)
    
    return jsonify({
        'total_suspects': suspect_count,
        'enrolled_suspects': enrolled_count,
        'total_alerts': len(alerts),
        'system_status': 'Operational' if stream_active else 'Offline',
        'recent_alerts': alerts[-5:][::-1] # Last 5 alerts, newest first
    })

# ==================== CONFIGURATION ROUTES ====================
@app.route('/configuration')
@login_required
def configuration():
    return render_template('configuration.html')

@app.route('/api/save-camera-config', methods=['POST'])
@login_required
def save_camera_config():
    """Save/Update camera configuration in a list"""
    data = request.get_json()
    camera_url = data.get('camera_url')
    source_type = data.get('source_type', 'ip_camera')
    index = data.get('index', 0) # Camera index 0-3
    name = data.get('name', f'Camera {index + 1}')
    
    if not camera_url:
        return jsonify({'success': False, 'message': 'Camera URL is required'}), 400
    
    configs = []
    if os.path.exists(CAMERA_CONFIG_FILE):
        try:
            with open(CAMERA_CONFIG_FILE, 'r') as f:
                content = json.load(f)
                if isinstance(content, list):
                    configs = content
                elif isinstance(content, dict) and 'config' in content:
                    configs = [content['config']]
                else:
                    configs = [content]
        except:
            configs = []

    # Ensure list is long enough
    while len(configs) <= index:
        configs.append(None)
    
    configs[index] = {
        'url': camera_url,
        'source_type': source_type,
        'name': name,
        'configured_at': datetime.now().isoformat()
    }
    
    # Save the list
    with open(CAMERA_CONFIG_FILE, 'w') as f:
        json.dump(configs, f, indent=2)
    
    return jsonify({'success': True, 'message': f'Camera {index + 1} configuration saved'})

@app.route('/api/get-cameras')
@login_required
def get_cameras():
    """Get all saved camera configurations"""
    configs = []
    if os.path.exists(CAMERA_CONFIG_FILE):
        try:
            with open(CAMERA_CONFIG_FILE, 'r') as f:
                content = json.load(f)
                configs = content if isinstance(content, list) else [content]
        except:
            pass
    return jsonify({'success': True, 'cameras': configs})

@app.route('/api/get-camera-config')
@login_required
def get_camera_config():
    """Get saved camera configuration"""
    if os.path.exists(CAMERA_CONFIG_FILE):
        with open(CAMERA_CONFIG_FILE, 'r') as f:
            config = json.load(f)
        return jsonify({'success': True, 'config': config})
    return jsonify({'success': True, 'config': {}}), 200

@app.route('/api/test-camera-connection', methods=['POST'])
@login_required
def test_camera_connection():
    """Test connection to camera"""
    data = request.get_json()
    camera_url = data.get('camera_url')
    source_type = data.get('source_type')
    
    try:
        if source_type == 'ip_camera' or source_type == 'cctv':
            cap = cv2.VideoCapture(camera_url)
        elif source_type == 'webcam':
            cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            return jsonify({'success': False, 'message': 'Failed to connect to camera'}), 400
        
        ret, frame = cap.read()
        cap.release()
        
        if not ret:
            return jsonify({'success': False, 'message': 'Failed to capture frame'}), 400
        
        return jsonify({'success': True, 'message': 'Camera connection successful'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/test-rtsp-connection', methods=['POST'])
@login_required
def test_rtsp_connection():
    """Test connection to RTSP camera without saving it"""
    data = request.get_json()
    rtsp_url = data.get('rtsp_url', '').strip()
    
    if not rtsp_url:
        return jsonify({'success': False, 'message': 'RTSP URL is required'}), 400
    
    try:
        # Try to open RTSP stream
        cap = cv2.VideoCapture(rtsp_url)
        
        if not cap.isOpened():
            return jsonify({
                'success': False, 
                'message': 'Failed to connect to RTSP camera. Check URL and ensure camera is accessible.'
            }), 400
        
        # Try to read a frame with timeout
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        ret, frame = cap.read()
        
        if not ret:
            cap.release()
            return jsonify({
                'success': False,
                'message': 'Connected but failed to receive video frames. Camera may be offline or stream unavailable.'
            }), 400
        
        frame_size = frame.shape
        cap.release()
        
        return jsonify({
            'success': True,
            'message': 'RTSP connection successful',
            'camera_info': 'RTSP Stream',
            'frame_size': f'{frame_size[1]}x{frame_size[0]}'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'RTSP connection error: {str(e)}'
        }), 400

# ==================== SUSPECT ENROLLMENT ROUTES ====================
@app.route('/enrollment')
@login_required
def enrollment():
    return render_template('enrollment.html')

# @app.route('/api/suspects', methods=['GET'])
# @login_required
# def get_suspects():
    """Get list of all suspects"""
    suspects = []
    suspects_dir = SUSPECTS_DIR
    
    if os.path.exists(suspects_dir):
        for suspect_name in os.listdir(suspects_dir):
            suspect_path = os.path.join(suspects_dir, suspect_name)
            if os.path.isdir(suspect_path):
                images = [f for f in os.listdir(suspect_path) 
                         if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp'))]
                
                # Check if enrolled
                enrolled = os.path.exists(os.path.join(SUSPECT_EMBEDDINGS_DIR, f'{suspect_name}.npy'))
                
                suspects.append({
                    'name': suspect_name,
                    'image_count': len(images),
                    'enrolled': enrolled,
                    'images': images
                })
    
    return jsonify(suspects)

# @app.route('/api/suspects/<suspect_name>', methods=['GET'])
# @login_required
# def get_suspect_images(suspect_name):
    """Get images for a specific suspect"""
    suspect_path = os.path.join(SUSPECTS_DIR, secure_filename(suspect_name))
    images = []
    
    if os.path.exists(suspect_path):
        for img_file in os.listdir(suspect_path):
            if img_file.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                images.append(img_file)
    
    return jsonify({'suspect': suspect_name, 'images': images})

@app.route('/api/suspects/<suspect_name>/images/<image_name>')
@login_required
def get_suspect_image(suspect_name, image_name):
    """Get a specific suspect image"""
    suspect_path = os.path.join(SUSPECTS_DIR, secure_filename(suspect_name))
    image_path = os.path.join(suspect_path, secure_filename(image_name))
    
    if os.path.exists(image_path):
        try:
            return send_file(image_path, mimetype='image/jpeg')
        except FileNotFoundError:
            return jsonify({'error': 'Image not found'}), 404
    
    return jsonify({'error': 'Image not found'}), 404

@app.route('/api/alerts/<filename>')
@login_required
def get_alert_image(filename):
    """Serve alert images"""
    ALERT_DIR_LOC = os.path.join(SCRIPT_DIR, "alerts")
    alert_path = os.path.join(ALERT_DIR_LOC, secure_filename(filename))
    
    if os.path.exists(alert_path):
        try:
            return send_file(alert_path, mimetype='image/jpeg')
        except FileNotFoundError:
            return jsonify({'error': 'Image not found'}), 404
            
    return jsonify({'error': 'Image not found'}), 404

@app.route('/api/create-suspect', methods=['POST'])
@login_required
def create_suspect():
    """Create a new suspect profile"""
    suspect_name = request.form.get('suspect_name')
    
    if not suspect_name:
        return jsonify({'success': False, 'message': 'Suspect name is required'}), 400
    
    suspect_path = os.path.join(SUSPECTS_DIR, secure_filename(suspect_name))
    os.makedirs(suspect_path, exist_ok=True)
    
    return jsonify({'success': True, 'message': f'Suspect profile created: {suspect_name}'})

@app.route('/api/upload-suspect-image/<suspect_name>', methods=['POST'])
@login_required
def upload_suspect_image(suspect_name):
    """Upload image for a suspect"""
    file = request.files.get('file') or request.files.get('image')
    if file is None:
        return jsonify({
            'success': False,
            'message': 'No file provided (expected form field "file")',
            'details': {
                'content_type': request.content_type,
                'files_keys': list(request.files.keys()),
                'form_keys': list(request.form.keys()),
            }
        }), 400

    angle = request.form.get('angle', 'frontal')
    
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No file selected'}), 400

    _, ext = os.path.splitext(file.filename)
    ext = ext.lower()

    if ext in {'.heic', '.heif'}:
        # iPhone photos are often HEIC/HEIF; convert to JPEG if pillow-heif is available.
        try:
            import pillow_heif  # type: ignore

            pillow_heif.register_heif_opener()
        except Exception:
            return jsonify({
                'success': False,
                'message': 'HEIC/HEIF images are not supported in this environment. Please convert to JPG/PNG and retry.',
                'details': {
                    'filename': file.filename,
                    'extension': ext,
                    'supported': sorted(ALLOWED_IMAGE_EXTENSIONS),
                }
            }), 400

    if not _is_allowed_image_filename(file.filename):
        return jsonify({
            'success': False,
            'message': f'Unsupported image type. Supported: {", ".join(sorted(ALLOWED_IMAGE_EXTENSIONS))}',
            'details': {
                'filename': file.filename,
                'extension': ext,
            }
        }), 400
    
    suspect_name = secure_filename(suspect_name)
    suspect_path = os.path.join(SUSPECTS_DIR, suspect_name)
    os.makedirs(suspect_path, exist_ok=True)
    
    # Save with angle prefix
    filename = secure_filename(f"{angle}_{file.filename}")
    filepath = os.path.join(suspect_path, filename)

    try:
        if ext in {'.heic', '.heif'}:
            # Convert to JPEG for broad browser compatibility.
            file.stream.seek(0)
            image = Image.open(file.stream).convert('RGB')
            filename = secure_filename(f"{angle}_{os.path.splitext(file.filename)[0]}.jpg")
            filepath = os.path.join(suspect_path, filename)
            image.save(filepath, format='JPEG', quality=95)
        else:
            file.save(filepath)
    except OSError as e:
        logger.exception("Failed saving uploaded suspect image")
        return jsonify({'success': False, 'message': f'Failed to save file: {str(e)}'}), 500
    
    return jsonify({
        'success': True, 
        'message': 'Image uploaded successfully',
        'filename': filename
    })


@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(error):
    return jsonify({
        'success': False,
        'message': f'File too large (max {app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)}MB)'
    }), 413

@app.route('/api/modify-image', methods=['POST'])
@login_required
def modify_image():
    """Apply image transformations (rotation, brightness, contrast, etc.)"""
    data = request.get_json()
    image_data = data.get('image')
    angle = data.get('angle', 0)
    brightness = data.get('brightness', 0)
    contrast = data.get('contrast', 1.0)
    
    try:
        # Decode base64 image
        image_array = np.frombuffer(
            base64.b64decode(image_data.split(',')[1]), 
            dtype=np.uint8
        )
        image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        
        # Apply transformations
        if angle != 0:
            h, w = image.shape[:2]
            center = (w // 2, h // 2)
            matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
            image = cv2.warpAffine(image, matrix, (w, h))
        
        if brightness != 0 or contrast != 1.0:
            image = cv2.convertScaleAbs(image, alpha=contrast, beta=brightness)
        
        # Encode to base64
        _, encoded = cv2.imencode('.jpg', image)
        b64_image = base64.b64encode(encoded).decode()
        
        return jsonify({
            'success': True,
            'image': f'data:image/jpeg;base64,{b64_image}'
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/enroll-suspects', methods=['POST'])
@login_required
def enroll_suspects():
    """Enroll all suspects (generate embeddings)"""
    try:
        enroller = SuspectEnroller()
        enroller.enroll_all_suspects()
        
        return jsonify({
            'success': True,
            'message': f'Enrollment complete: {enroller.enrolled_count} suspects'
        })
    except Exception as e:
        logger.error(f"Enrollment error: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/delete-suspect/<suspect_name>', methods=['DELETE'])
@login_required
def delete_suspect(suspect_name):
    """Delete a suspect profile"""
    suspect_name = secure_filename(suspect_name)
    suspect_path = os.path.join('suspects', suspect_name)
    
    import shutil
    if os.path.exists(suspect_path):
        shutil.rmtree(suspect_path)
    
    # Also delete embedding if exists
    embedding_path = os.path.join('suspect_embeddings', f'{suspect_name}.npy')
    if os.path.exists(embedding_path):
        os.remove(embedding_path)
    
    return jsonify({'success': True, 'message': f'Suspect deleted: {suspect_name}'})

@app.route('/api/delete-image/<suspect_name>/<image_name>', methods=['DELETE'])
@login_required
def delete_image(suspect_name, image_name):
    """Delete a specific image"""
    suspect_name = secure_filename(suspect_name)
    image_name = secure_filename(image_name)
    image_path = os.path.join('suspects', suspect_name, image_name)
    
    if os.path.exists(image_path):
        os.remove(image_path)
        return jsonify({'success': True, 'message': 'Image deleted'})
    
    return jsonify({'success': False, 'message': 'Image not found'}), 404

# ==================== MONITORING ROUTES ====================
@app.route('/monitoring')
@login_required
def monitoring():
    return render_template('monitoring.html')

@app.route('/api/start-monitoring', methods=['POST'])
@login_required
def start_monitoring():
    """Start live video monitoring"""
    global matcher_instance, stream_active
    
    data = request.get_json()
    camera_url = data.get('camera_url', stream_config.get('camera_url'))
    
    if not camera_url:
        return jsonify({'success': False, 'message': 'Camera URL not configured'}), 400
    
    # Auto-format URL if needed
    camera_url = camera_url.strip()
    logger.info(f"[Monitor] Raw camera URL: {camera_url}")
    
    # Fix common formatting mistakes
    # Replace dots with colons between IP and port (e.g., 192.168.1.1.8080 → 192.168.1.1:8080)
    import re
    if re.match(r'^\d+\.\d+\.\d+\.\d+\.\d+$', camera_url):
        # Pattern: XXX.XXX.XXX.XXX.PORT (5 dot-separated numbers)
        parts = camera_url.split('.')
        camera_url = '.'.join(parts[:4]) + ':' + parts[4]
        logger.info(f"[Monitor] Fixed IP:PORT format: {camera_url}")
    
    # Handle IP:PORT format (e.g., 192.168.1.1:8080)
    if not camera_url.startswith(('http://', 'https://', 'rtsp://')):
        if ':' not in camera_url:
            # No port specified, assume plain IP - add http and default port 8080
            camera_url = f'http://{camera_url}:8080'
            logger.info(f"[Monitor] Added default port 8080: {camera_url}")
        else:
            # Has port, just add http protocol
            camera_url = f'http://{camera_url}'
            logger.info(f"[Monitor] Added http protocol: {camera_url}")
    
    # Ensure video path has /video endpoint for IP webcam
    if 'http://' in camera_url and not camera_url.endswith('/video'):
        if camera_url.endswith('/'):
            camera_url = camera_url + 'video'
        else:
            camera_url = camera_url + '/video'
        logger.info(f"[Monitor] Added /video endpoint: {camera_url}")
    
    logger.info(f"[Monitor] Final URL: {camera_url}")
    
    if stream_active:
        return jsonify({'success': False, 'message': 'Stream already active'}), 400
    
    try:
        matcher_instance = LiveMatcher()
        if len(matcher_instance.suspect_db) == 0:
            return jsonify({'success': False, 'message': 'No suspects enrolled. Please enroll suspects first in the Enrollment tab'}), 400
        
        stream_active = True
        stream_config['camera_url'] = camera_url
        
        # Start monitoring in background thread
        thread = threading.Thread(
            target=run_monitoring_stream,
            args=(camera_url,),
            daemon=True
        )
        thread.start()
        
        return jsonify({
            'success': True,
            'message': 'Monitoring started',
            'suspects_monitored': len(matcher_instance.suspect_db),
            'camera_url': camera_url
        })
    except Exception as e:
        stream_active = False
        logger.error(f"Monitoring error: {str(e)}")
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 400

@app.route('/api/analyze-frame', methods=['POST'])
@login_required
def analyze_client_frame():
    """Analyze a single frame sent from client (Browser/App Relay Mode)"""
    global matcher_instance
    
    # Initialize matcher if needed
    if matcher_instance is None:
        try:
            matcher_instance = LiveMatcher()
        except:
            return jsonify({'success': False, 'message': 'AI Engine failed to initialize'}), 500

    try:
        # Check for image file
        file = request.files.get('frame')
        if not file:
            return jsonify({'success': False, 'message': 'No frame provided'}), 400
            
        # Convert to CV2 format
        file_bytes = np.frombuffer(file.read(), np.uint8)
        frame = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
        
        if frame is None:
            return jsonify({'success': False, 'message': 'Invalid frame data'}), 400
            
        # Run Detection logic (simplified version of running_monitoring_stream)
        # We process the frame but don't loop
        
        # 1. Detect & Match
        processed_frame, alerts = matcher_instance.process_frame(frame)
        
        # 2. Return results (bounding boxes and alerts)
        # Convert processed frame back to base64 to show user the "AI View"
        _, buffer = cv2.imencode('.jpg', processed_frame, [cv2.IMWRITE_JPEG_QUALITY, 60])
        b64_frame = base64.b64encode(buffer).decode('utf-8')
        
        return jsonify({
            'success': True,
            'processed_image': f"data:image/jpeg;base64,{b64_frame}",
            'alerts': alerts, # Return any new alerts
            'suspects_found': [a['suspect'] for a in alerts] # List names
        })
        
    except Exception as e:
        logger.error(f"Frame analysis error: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/test-camera', methods=['POST'])
@login_required
def test_camera():
    """Test camera connection"""
    data = request.get_json()
    camera_url = data.get('camera_url', '').strip()
    
    if not camera_url:
        return jsonify({'success': False, 'message': 'No camera URL provided'}), 400
    
    logger.info(f"[TestCamera] Raw URL: {camera_url}")
    
    # Fix common formatting mistakes
    import re
    if re.match(r'^\d+\.\d+\.\d+\.\d+\.\d+$', camera_url):
        # Pattern: XXX.XXX.XXX.XXX.PORT (5 dot-separated numbers)
        parts = camera_url.split('.')
        camera_url = '.'.join(parts[:4]) + ':' + parts[4]
        logger.info(f"[TestCamera] Fixed IP:PORT format: {camera_url}")
    
    # Auto-format URL
    if not camera_url.startswith(('http://', 'https://', 'rtsp://')):
        if ':' not in camera_url:
            camera_url = f'http://{camera_url}:8080'
        else:
            camera_url = f'http://{camera_url}'
    
    # Add /video endpoint if needed
    if 'http://' in camera_url and not camera_url.endswith('/video'):
        if not camera_url.endswith('/'):
            camera_url = camera_url + '/video'
        else:
            camera_url = camera_url + 'video'
    
    logger.info(f"[TestCamera] Formatted URL: {camera_url}")
    
    try:
        cap = cv2.VideoCapture(camera_url)
        if not cap.isOpened():
            logger.error(f"[TestCamera] Failed to open: {camera_url}")
            return jsonify({
                'success': False, 
                'message': f'Failed to connect to camera at {camera_url}. Check IP address and network connectivity.',
                'formatted_url': camera_url
            }), 400
        
        ret, frame = cap.read()
        cap.release()
        
        if not ret or frame is None:
            logger.error(f"[TestCamera] No frame from: {camera_url}")
            return jsonify({
                'success': False, 
                'message': f'Connected to {camera_url} but failed to get video frame. Ensure IP Webcam app is streaming.',
                'formatted_url': camera_url
            }), 400
        
        logger.info(f"[TestCamera] Success: {frame.shape}")
        return jsonify({
            'success': True,
            'message': 'Camera test successful! Video feed is ready.',
            'formatted_url': camera_url,
            'frame_size': f"{frame.shape[1]}x{frame.shape[0]}"
        })
    except Exception as e:
        logger.error(f"[TestCamera] Error: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error connecting to camera: {str(e)}',
            'formatted_url': camera_url
        }), 400

@app.route('/api/stop-monitoring', methods=['POST'])
@login_required
def stop_monitoring():
    """Stop live video monitoring"""
    global stream_active
    stream_active = False
    return jsonify({'success': True, 'message': 'Monitoring stopped'})

@app.route('/api/video-feed')
@login_required
def video_feed():
    """Stream video frames as MJPEG with optimized compression for minimal lag"""
    def generate():
        global current_frame, stream_active
        frame_count = 0
        empty_count = 0
        skip_frames = 0
        import time
        
        while stream_active or frame_count < 5:
            with frame_lock:
                if current_frame is not None and current_frame.shape[0] > 0:
                    try:
                        # Skip every other frame to reduce lag (stream ~15 FPS)
                        skip_frames += 1
                        if skip_frames % 2 == 0:  # Send every 2nd frame
                            # Use lower JPEG quality (50-60) for faster transmission and lower latency
                            _, buffer = cv2.imencode('.jpg', current_frame, [cv2.IMWRITE_JPEG_QUALITY, 55])
                            frame_bytes = buffer.tobytes()
                            
                            if len(frame_bytes) > 0:
                                yield (b'--frame\r\n'
                                       b'Content-Type: image/jpeg\r\n'
                                       b'Content-Length: ' + str(len(frame_bytes)).encode() + b'\r\n\r\n' +
                                       frame_bytes + b'\r\n')
                                frame_count += 1
                                empty_count = 0
                            else:
                                empty_count += 1
                        else:
                            continue
                    except Exception as e:
                        logger.error(f"[VideoFeed] Encoding error: {str(e)}")
                        empty_count += 1
                else:
                    empty_count += 1
            
            # Minimal sleep for lower latency polling
            time.sleep(0.016)  # Reduced from 0.033 for more responsive updates
    
    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/monitoring-status')
@login_required
def monitoring_status():
    """Get current monitoring status"""
    global matcher_instance, current_frame
    
    frame_available = False
    frame_size = None
    
    with frame_lock:
        if current_frame is not None and current_frame.shape[0] > 0:
            frame_available = True
            frame_size = f"{current_frame.shape[1]}x{current_frame.shape[0]}"
    
    if matcher_instance:
        return jsonify({
            'active': stream_active,
            'camera_url': stream_config.get('camera_url'),
            'frame_count': matcher_instance.frame_count,
            'active_tracks': len(matcher_instance.tracks),
            'total_alerts': len(matcher_instance.alerts),
            'frame_available': frame_available,
            'frame_size': frame_size,
            'camera_url': stream_config.get('camera_url', 'Not set')
        })
    
    return jsonify({
        'active': False,
        'frame_available': False,
        'message': 'No matcher instance'
    })

@app.route('/api/analyze-video', methods=['POST'])
@login_required
def analyze_video():
    """Analyze an uploaded video file for suspects with visual outputs and real ML detection"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No video file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No selected file'}), 400
    
    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    
    try:
        matcher = LiveMatcher()
        if len(matcher.suspect_db) == 0:
            return jsonify({'success': False, 'message': 'No suspects enrolled. Please enroll suspects first.'}), 400
        
        cap = cv2.VideoCapture(filepath)
        if not cap.isOpened():
            return jsonify({'success': False, 'message': 'Failed to open video file'}), 400
        
        # Get video properties
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        logger.info(f"[OfflineAnalysis] Starting analysis of {filename} ({width}x{height} @ {fps}fps, {total_frames} frames)")
        logger.info(f"[OfflineAnalysis] Suspects in DB: {list(matcher.suspect_db.keys())}")
        
        # Create output video path as MP4 (we convert via ffmpeg for browser compatibility)
        output_video_name = f"analyzed_{int(datetime.now().timestamp())}_{secure_filename(file.filename.rsplit('.', 1)[0])}.mp4"
        temp_avi_path = os.path.join(app.config['OUTPUT_FOLDER'], f"temp_{output_video_name.rsplit('.', 1)[0]}.avi")
        output_video_path = os.path.join(app.config['OUTPUT_FOLDER'], output_video_name)
        
        # Initialize video writer with MJPEG codec (most reliable on Windows)
        # We'll create AVI first, then convert to MP4 using ffmpeg
        fourcc = cv2.VideoWriter_fourcc(*'MJPG')
        out = cv2.VideoWriter(temp_avi_path, fourcc, fps, (width, height))
        
        if not out.isOpened():
            logger.error(f"[OfflineAnalysis] Failed to open video writer with MJPEG codec!")
            return jsonify({'success': False, 'message': 'Failed to initialize video writer'}), 500
        
        # Track detections for this analysis
        frame_count = 0
        processed_frame_count = 0
        alerts_found = []
        suspect_detections = defaultdict(list)
        initial_alerts_count = len(matcher.alerts)
        
        # Skip 6 frames for offline mode (faster processing)
        OFFLINE_FRAME_SKIP = 6
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_count += 1
            frame_time = frame_count / fps
            
            # Process only every Nth frame for offline mode (skip 10 frames)
            # Process only every Nth frame for offline mode (skip 10 frames)
            if frame_count % OFFLINE_FRAME_SKIP == 0:
                processed_frame_count += 1
                # Process frame with matcher (includes face detection and matching)
                processed_frame = matcher.process_frame(frame.copy())
                
                # Check for NEW alerts generated in this frame
                current_alert_count = len(matcher.alerts)
                if current_alert_count > initial_alerts_count:
                    # New alerts were generated
                    new_alerts = matcher.alerts[initial_alerts_count:]
                    for alert in new_alerts:
                        if alert not in alerts_found:
                            alert_data = {
                                'suspect': alert.get('suspect', 'Unknown'),
                                'confidence': float(alert.get('similarity', 0.0)),
                                'frame_index': frame_count,
                                'time_offset': frame_time,
                                'timestamp': datetime.now().isoformat()
                            }
                            alerts_found.append(alert_data)
                            suspect_name = alert.get('suspect', 'Unknown')
                            
                            logger.info(f"[OfflineAnalysis] 🚨 ALERT - {suspect_name} at frame {frame_count} ({frame_time:.2f}s) | Confidence: {alert.get('similarity', 0.0):.2f}")
                            
                            suspect_detections[suspect_name].append({
                                'frame': frame_count,
                                'time': frame_time,
                                'confidence': float(alert.get('similarity', 0.0))
                            })
                    initial_alerts_count = current_alert_count
            else:
                # Copy frame without processing for faster output video
                processed_frame = frame.copy()
            
            # Write processed frame to output video with bounding boxes
            out.write(processed_frame)
            
            if frame_count % 100 == 0:
                logger.info(f"[OfflineAnalysis] Processed {processed_frame_count}/{total_frames // OFFLINE_FRAME_SKIP} detection frames ({frame_count}/{total_frames} total), found {len(alerts_found)} alerts")
        
        cap.release()
        out.release()
        
        def _is_mp4_container(path: str) -> bool:
            try:
                with open(path, 'rb') as f:
                    head = f.read(32)
                # MP4/ISO BMFF typically contains an 'ftyp' box near the beginning.
                return b'ftyp' in head
            except Exception:
                return False

        def _run_ffmpeg_convert(ffmpeg_exe: str, vcodec: str) -> Optional[str]:
            # No audio is produced by OpenCV, so disable audio (-an) to avoid ffmpeg failures.
            cmd = [
                ffmpeg_exe,
                '-hide_banner',
                '-loglevel', 'error',
                '-y',
                '-i', temp_avi_path,
                '-an',
                '-c:v', vcodec,
                '-pix_fmt', 'yuv420p',
                '-movflags', '+faststart',
                '-preset', 'veryfast',
                '-crf', '23',
                output_video_path,
            ]
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            except FileNotFoundError:
                return f"ffmpeg executable not found: {ffmpeg_exe}"
            if result.returncode != 0:
                return (result.stderr or result.stdout or '').strip() or f"ffmpeg failed with code {result.returncode}"
            if not os.path.exists(output_video_path) or os.path.getsize(output_video_path) == 0:
                return "ffmpeg reported success but produced no output file"
            if not _is_mp4_container(output_video_path):
                return "Output file is not a valid MP4 container (missing ftyp)"
            return None

        # Convert AVI to MP4 (H.264 preferred) for browser compatibility.
        # IMPORTANT: If AVI data is served with .mp4, HTML5 video often shows black/0:00.
        try:
            logger.info(f"[OfflineAnalysis] Converting AVI to MP4: {temp_avi_path} -> {output_video_path}")

            ffmpeg_exe = 'ffmpeg'
            try:
                import imageio_ffmpeg  # type: ignore
                ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
                logger.info(f"[OfflineAnalysis] Using bundled ffmpeg: {ffmpeg_exe}")
            except Exception as e:
                logger.warning(f"[OfflineAnalysis] imageio-ffmpeg not available ({e}); trying system ffmpeg")

            # Try a small set of common H.264 encoders, then fall back.
            # (Bundled ffmpeg builds may not include libx264.)
            codec_attempts = ['libx264', 'libopenh264', 'h264', 'mpeg4']
            last_error: Optional[str] = None
            for codec in codec_attempts:
                logger.info(f"[OfflineAnalysis] ffmpeg encode attempt: {codec}")
                err = _run_ffmpeg_convert(ffmpeg_exe, codec)
                if err is None:
                    logger.info(f"[OfflineAnalysis] ✅ Successfully converted to MP4 using {codec}")
                    last_error = None
                    break
                last_error = err
                logger.warning(f"[OfflineAnalysis] ffmpeg attempt failed ({codec}): {err}")

            if last_error is not None:
                return jsonify({
                    'success': False,
                    'message': 'Output video conversion failed. ffmpeg could not produce a valid MP4 for browser playback.',
                    'details': last_error
                }), 500

            # Delete temp AVI file
            try:
                os.remove(temp_avi_path)
                logger.info("[OfflineAnalysis] Cleaned up temp AVI file")
            except Exception:
                pass
        except subprocess.TimeoutExpired:
            logger.error("[OfflineAnalysis] ffmpeg conversion timed out")
            return jsonify({'success': False, 'message': 'Output video conversion timed out'}), 500
        except Exception as e:
            logger.error(f"[OfflineAnalysis] ffmpeg conversion error: {str(e)}")
            return jsonify({'success': False, 'message': f'Output video conversion error: {str(e)}'}), 500
        
        # Verify output video was created
        if os.path.exists(output_video_path):
            file_size = os.path.getsize(output_video_path)
            logger.info(f"[OfflineAnalysis] ✅ Output video ready: {output_video_name} ({file_size} bytes)")
        else:
            logger.error(f"[OfflineAnalysis] ❌ Output video file was NOT created: {output_video_path}")
            return jsonify({'success': False, 'message': 'Failed to create output video'}), 500

        # Final sanity check: ensure browser-playable MP4 container.
        if not _is_mp4_container(output_video_path):
            logger.error(f"[OfflineAnalysis] ❌ Output file is not a valid MP4 container: {output_video_path}")
            return jsonify({
                'success': False,
                'message': 'Generated output is not a valid MP4 (browser cannot play it). Check ffmpeg availability/codecs and retry.'
            }), 500
        
        logger.info(f"[OfflineAnalysis] ✅ Analysis complete. Found {len(alerts_found)} total detections across {processed_frame_count} processed frames")
        
        # Prepare summary
        summary = {
            'total_frames': frame_count,
            'duration_seconds': frame_time,
            'fps': fps,
            'detections_count': len(alerts_found),
            'suspects_detected': list(suspect_detections.keys()),
            'suspect_summary': {}
        }
        
        # Add suspect summary if we have detections
        if suspect_detections:
            summary['suspect_summary'] = {
                suspect: {
                    'detection_count': len(detections),
                    'first_detection_frame': min(d['frame'] for d in detections),
                    'last_detection_frame': max(d['frame'] for d in detections),
                    'avg_confidence': sum(d['confidence'] for d in detections) / len(detections) if detections else 0
                }
                for suspect, detections in suspect_detections.items()
            }
        
        # Keep the uploaded file for user to modify if needed
        logger.info(f"[OfflineAnalysis] Keeping uploaded file for user modifications: {filename}")
        
        # Clean up old analyzed videos (keep only last 5)
        try:
            output_files = sorted([f for f in os.listdir(app.config['OUTPUT_FOLDER']) 
                                  if f.startswith('analyzed_')], 
                                 key=lambda x: os.path.getctime(os.path.join(app.config['OUTPUT_FOLDER'], x)))
            if len(output_files) > 5:
                for old_file in output_files[:-5]:
                    try:
                        os.remove(os.path.join(app.config['OUTPUT_FOLDER'], old_file))
                        logger.info(f"[OfflineAnalysis] Cleaned up old output video: {old_file}")
                    except:
                        pass
        except:
            pass
        
        logger.info(f"[OfflineAnalysis] Returning {len(alerts_found)} alerts with output video: {output_video_name}")
        
        return jsonify({
            'success': True,
            'message': f'Analysis complete. Found {len(alerts_found)} suspect detections.',
            'alerts': alerts_found,
            'summary': summary,
            'output_video': output_video_name,
            'video_dims': {'width': width, 'height': height},
            'fps': fps
        })
        
    except Exception as e:
        logger.error(f"[OfflineAnalysis] Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Analysis error: {str(e)}'}), 500

@app.route('/api/download-analyzed-video/<video_name>')
@login_required
def download_analyzed_video(video_name):
    """Stream the analyzed video with bounding boxes for playback in browser"""
    try:
        video_path = os.path.join(app.config['OUTPUT_FOLDER'], secure_filename(video_name))
        logger.info(f"[Video Stream] Request for: {video_name}")
        logger.info(f"[Video Stream] Full path: {video_path}")
        logger.info(f"[Video Stream] File exists: {os.path.exists(video_path)}")
        
        if os.path.exists(video_path):
            file_size = os.path.getsize(video_path)
            logger.info(f"[Video Stream] Serving video: {video_name} ({file_size} bytes)")
            # Determine correct MIME type based on file extension
            if video_name.endswith('.avi'):
                mimetype = 'video/x-msvideo'
            else:
                mimetype = 'video/mp4'
            
            # Stream video for playback in browser with range support
            return send_file(
                video_path, 
                mimetype=mimetype,
                as_attachment=False,
                conditional=True,
                download_name=video_name
            )
        logger.error(f"[Video Stream] Video file not found: {video_path}")
        return jsonify({'error': 'Video not found', 'path': video_path}), 404
    except Exception as e:
        logger.error(f"[Video Stream] Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/alerts')
@login_required
def get_alerts():
    """Get alert history"""
    alerts = []
    if os.path.exists('alerts.json'):
        with open('alerts.json', 'r') as f:
            alerts = json.load(f)
    
    # Return latest 50 alerts
    return jsonify(alerts[-50:])



def run_monitoring_stream(camera_url):
    """Background thread for live monitoring with optimized latency"""
    global matcher_instance, stream_active, current_frame
    
    try:
        logger.info(f"[Stream] Attempting to open camera: {camera_url}")
        cap = cv2.VideoCapture(camera_url)
        
        if not cap.isOpened():
            logger.error(f"[Stream] Failed to open camera: {camera_url}")
            stream_active = False
            return
        
        logger.info(f"[Stream] Camera opened successfully")
        
        # Optimize camera properties for minimal latency
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimize buffer to 1 frame for low latency
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)  # Set target FPS
        # Disable autofocus if available to reduce latency from focus adjustments
        try:
            cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
        except:
            pass  # Not all cameras support autofocus control
        
        frame_count = 0
        error_count = 0
        
        while stream_active:
            ret, frame = cap.read()
            frame_count += 1
            
            if not ret:
                error_count += 1
                logger.warning(f"[Stream] Failed to grab frame (error {error_count})")
                
                if error_count > 10:  # Stop after 10 consecutive failures
                    logger.error("[Stream] Too many frame read failures, stopping")
                    break
                continue
            
            error_count = 0  # Reset error count on successful read
            
            # Ensure frame is valid
            if frame is None or frame.shape[0] == 0:
                logger.warning("[Stream] Invalid frame received")
                continue
            
            try:
                # Process frame with matcher
                processed_frame = matcher_instance.process_frame(frame)
                
                # Update global frame for streaming
                with frame_lock:
                    current_frame = processed_frame.copy()
                
                if frame_count % 30 == 0:  # Log every 30 frames
                    logger.info(f"[Stream] Processed {frame_count} frames, frame size: {frame.shape}")
                    
            except Exception as e:
                logger.error(f"[Stream] Error processing frame: {str(e)}")
                error_count += 1
                continue
            
        cap.release()
        logger.info(f"[Stream] Camera stream closed after {frame_count} frames")
    except Exception as e:
        logger.error(f"[Stream] Fatal error: {str(e)}")
    finally:
        stream_active = False
        logger.info("[Stream] Stream stopped")

# ==================== ERROR HANDLERS ====================
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({'error': 'Internal server error'}), 500

# ==================== STREAM PROCESSING ====================
def background_stream_processor(rtsp_url):
    global matcher_instance, stream_active, stream_config
    
    logger.info(f"Starting background processor for: {rtsp_url}")
    matcher = LiveMatcher()
    matcher_instance = matcher
    stream_active = True
    
    # Open Stream
    cap = cv2.VideoCapture(rtsp_url)
    if not cap.isOpened():
        logger.error("Could not open RTSP stream in background thread")
        stream_active = False
        return

    frame_count = 0
    while stream_active:
        ret, frame = cap.read()
        if not ret:
            logger.warning("Stream interrupted, attempting reconnect...")
            cap.release()
            cv2.waitKey(1000) # Wait 1s
            cap = cv2.VideoCapture(rtsp_url)
            continue
        
        # Process every 5th frame to save CPU
        frame_count += 1
        if frame_count % 5 != 0:
            continue
            
        # Run Detection
        try:
            results = matcher.process_frame(frame)
            
            # Handle Alerts
            if results:
                for res in results:
                    alert = {
                        "time": datetime.now().strftime("%H:%M:%S"),
                        "event": f"SUSPECT FOUND: {res['name']}",
                        "type": "danger",
                        "cam": stream_config.get('name', 'Remote Cam'),
                        "confidence": float(res['confidence'])
                    }
                    
                    # Store alert (simple JSON append for now)
                    if os.path.exists(ALERTS_FILE):
                        with open(ALERTS_FILE, 'r+') as f:
                            try:
                                data = json.load(f)
                            except:
                                data = []
                            data.append(alert)
                            f.seek(0)
                            json.dump(data[-50:], f) # Keep last 50
                            f.truncate()
                    else:
                        with open(ALERTS_FILE, 'w') as f:
                            json.dump([alert], f)

        except Exception as e:
            logger.error(f"Error in processing loop: {e}")
            
    cap.release()
    logger.info("Background processor stopped")


@app.route('/api/start-stream', methods=['POST'])
@login_required
def start_stream():
    global stream_active, stream_config
    
    data = request.get_json()
    rtsp_url = data.get('url')
    name = data.get('name', 'Camera')
    
    if not rtsp_url:
        return jsonify({'success': False, 'message': 'URL required'}), 400
        
    if stream_active:
        stream_active = False
        import time
        time.sleep(1) # Give it a sec
        
    stream_config = {'camera_url': rtsp_url, 'name': name}
    
    try:
        t = threading.Thread(target=background_stream_processor, args=(rtsp_url,))
        t.daemon = True
        t.start()
        return jsonify({'success': True, 'message': 'Stream processing started'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/stop-stream', methods=['POST'])
@login_required
def stop_stream():
    global stream_active
    stream_active = False
    return jsonify({'success': True, 'message': 'Stream stopped'})

# ==================== TOKEN GENERATION ====================
@app.route('/api/generate-token', methods=['POST'])
@login_required
def generate_token_route():
    try:
        import jwt
        from datetime import datetime, timedelta
        
        # Generate token locally to avoid import issues
        data = request.get_json() or {}
        client_id = data.get('client_id', f"agent_{int(datetime.now().timestamp())}")
        
        payload = {
            'client_id': client_id,
            'camera_name': 'Windows Agent',
            'exp': datetime.utcnow() + timedelta(hours=24),
            'iat': datetime.utcnow()
        }
        
        token = jwt.encode(payload, 'CHANGE_ME_IN_PRODUCTION_12345', algorithm='HS256')
        return jsonify({'success': True, 'token': token})
    except Exception as e:
        logging.error(f"Token generation error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== CLEAR ALERTS ====================
@app.route('/api/monitoring/clear-alerts', methods=['POST'])
@app.route('/api/clear-alerts', methods=['POST'])
@login_required
def clear_alerts():
    try:
        # Clear in-memory alerts
        global matcher_instance
        if matcher_instance:
            matcher_instance.recent_alerts = []
        
        # Clear alerts file
        with open(ALERTS_FILE, 'w') as f:
            json.dump([], f)
        
        return jsonify({'success': True})
    except Exception as e:
        logging.error(f"Clear alerts error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== MONITORING API (For React Frontend) ====================
@app.route('/api/monitoring/cameras', methods=['GET'])
@login_required
def get_monitoring_cameras():
    try:
        with open(CAMERA_CONFIG_FILE, 'r') as f:
            cameras = json.load(f)
        return jsonify(cameras)
    except:
        return jsonify([])

@app.route('/api/monitoring/status', methods=['GET'])
@login_required
def get_monitoring_status():
    global matcher_instance
    camera_id = request.args.get('camera_id')
    
    return jsonify({
        'active': matcher_instance is not None and getattr(matcher_instance, 'running', False),
        'camera_id': camera_id
    })

@app.route('/api/monitoring/start', methods=['POST'])
@login_required
def start_monitoring_direct():
    return start_monitoring()

@app.route('/api/monitoring/stop', methods=['POST'])
@login_required
def stop_monitoring_direct():
    return stop_monitoring()

# @app.route('/api/monitoring/save-config', methods=['POST'])
# @login_required
# def save_monitoring_config():
#     return save_camera_config()

# @app.route('/api/monitoring/video_feed/<int:camera_id>')
# def monitoring_video_feed(camera_id):
#     return video_feed()

# @app.route('/api/dashboard/stats', methods=['GET'])
# @login_required
# def get_dashboard_stats_api():
#    from coreai.api.dashboard import get_stats
#    return get_stats()


# ==================== CATCH ALL ROUTE (MUST BE LAST) ====================
@app.route('/<path:path>')
def catch_all(path):
    # API Routes should fallback to 404, not index.html
    if path.startswith('api/') or path.startswith('uploads/'):
        return jsonify({"error": "Not Found"}), 404
        
    # Serve static files if they exist in dist
    if os.path.exists(os.path.join(DIST_DIR, path)):
        return send_from_directory(DIST_DIR, path)
        
    # React Router Fallback
    return send_from_directory(DIST_DIR, 'index.html')

# ==================== RUN APPLICATION ====================
if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000)
