from flask import Blueprint, jsonify, Response, request, stream_with_context
from coreai.services.stream_manager import stream_manager
from coreai.models import CameraConfig
from coreai.database import db
import cv2
import time
import requests
import numpy as np

monitoring_bp = Blueprint('monitoring', __name__)

@monitoring_bp.route('/video_feed/<int:camera_id>')
def video_feed(camera_id):
    """Serve MJPEG stream for a specific camera (database cameras)"""
    return Response(gen_frames(camera_id), 
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@monitoring_bp.route('/video_feed/<string:client_id>')
def video_feed_ws(client_id):
    """Serve MJPEG stream for WebSocket clients (agent streams)"""
    # Proxy to the FastAPI WebSocket server
    WS_SERVER_URL = "http://127.0.0.1:8001"
    
    def proxy_stream():
        try:
            # Stream from the FastAPI server
            with requests.get(f"{WS_SERVER_URL}/video_feed?client_id={client_id}", stream=True, timeout=30) as r:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        yield chunk
        except Exception as e:
            # Return error frame if WebSocket server is not available
            # Create a simple error message frame
            error_img = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(error_img, "WebSocket Server Unavailable", (50, 240), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            ret, buffer = cv2.imencode('.jpg', error_img)
            frame_bytes = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    
    return Response(proxy_stream(), 
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@monitoring_bp.route('/test-connection', methods=['POST'])
def test_connection():
    """Test connection to a camera URL without saving"""
    data = request.get_json(silent=True) or {}
    url = data.get('url') or data.get('camera_url')
    
    if not url:
        return jsonify({'success': False, 'message': 'URL is required'}), 400
        
    try:
        # Handle numeric webcam IDs
        if str(url).isdigit():
            src = int(url)
        else:
            src = url
            
        # Try to open capture
        cap = cv2.VideoCapture(src)
        
        # Set a reasonable timeout if possible (not supported by all backends but good practice)
        # cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000)
        
        if not cap.isOpened():
             return jsonify({'success': False, 'message': 'Failed to open video source'}), 400
             
        # Try to read one frame
        ret, frame = cap.read()
        cap.release()
        
        if ret and frame is not None and frame.size > 0:
            return jsonify({'success': True, 'message': 'Connection successful'})
        else:
             return jsonify({'success': False, 'message': 'Connected but failed to read frame'}), 400
             
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 400

def gen_frames(camera_id):
    while True:
        frame = stream_manager.get_frame(camera_id)
        if frame is None:
            time.sleep(0.1)
            continue
            
        # Boost quality for MJPEG stream
        ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 98])
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

@monitoring_bp.route('/status')
def monitoring_status():
    """Get overall system monitoring status"""
    from flask import request
    camera_id = request.args.get('camera_id', type=int)
    
    # If no specific camera requested, check if any is active
    active_streams = stream_manager.get_all_streams()
    is_active = len(active_streams) > 0
    
    # Get stats for the specific camera if available
    camera_url = None
    frame_count = 0
    active_tracks = 0
    active_camera_id = None
    fps = 0
    ai_fps = 0
    stream = None
    
    if camera_id is not None and camera_id in active_streams:
        stream = active_streams[camera_id]
        camera_url = stream.url
        active_camera_id = camera_id
        is_active = stream.active
        if stream.matcher:
            frame_count = stream.matcher.frame_count
            active_tracks = len(stream.matcher.tracks)
        fps = stream.stats.get('fps', 0)
        ai_fps = stream.stats.get('ai_fps', 0)
    elif is_active:
        # Just pick the first one's stats for global view
        stream = next(iter(active_streams.values()))
        camera_url = stream.url
        active_camera_id = next(iter(active_streams.keys()))
        if stream.matcher:
            frame_count = stream.matcher.frame_count
            active_tracks = len(stream.matcher.tracks)
        fps = stream.stats.get('fps', 0)
        ai_fps = stream.stats.get('ai_fps', 0)

    return jsonify({
        'active': is_active,
        'camera_url': camera_url,
        'active_camera_id': active_camera_id,
        'frame_count': frame_count,
        'active_tracks': active_tracks,
        'fps': fps,
        'ai_fps': ai_fps,
        'resolution': f"{stream.stats.get('width', 0)}x{stream.stats.get('height', 0)}" if stream is not None else "N/A"
    })

@monitoring_bp.route('/cameras', methods=['GET'])
def get_cameras():
    cameras = CameraConfig.query.order_by(CameraConfig.id).all()
    active_streams = stream_manager.get_all_streams()
    
    result = []
    for cam in cameras:
        is_active = cam.id in active_streams and active_streams[cam.id].active
        result.append({
            'id': cam.id,
            'name': cam.name,
            'url': cam.url,
            'type': cam.source_type,
            'enabled': cam.enabled,
            'status': 'Online' if is_active else 'Offline'
        })
    return jsonify({'cameras': result})

@monitoring_bp.route('/save-config', methods=['POST'])
def save_camera_config():
    """Save/Update camera configuration"""
    data = request.get_json(silent=True) or {}
    camera_url = data.get('camera_url')
    name = data.get('name')
    source_type = data.get('source_type', 'ip_camera')
    camera_id = data.get('id') # Optional ID for updating existing

    if not camera_url:
        return jsonify({'success': False, 'message': 'Camera URL is required'}), 400

    try:
        if camera_id:
            cam = CameraConfig.query.get(camera_id)
            if cam:
                cam.url = camera_url
                cam.name = name or cam.name
                cam.source_type = source_type
            else:
                return jsonify({'success': False, 'message': 'Camera not found'}), 404
        else:
            # Create new
            cam = CameraConfig(
                name=name or f"Camera {CameraConfig.query.count() + 1}",
                url=camera_url,
                source_type=source_type
            )
            db.session.add(cam)
        
        db.session.commit()
        return jsonify({'success': True, 'message': 'Camera configuration saved', 'id': cam.id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@monitoring_bp.route('/config', methods=['GET', 'POST'])
def camera_config_legacy():
    """Wrapper for legacy /config endpoint used in CameraSetup.tsx"""
    if request.method == 'GET':
        cam = CameraConfig.query.first()
        if not cam:
            return jsonify({'success': False, 'message': 'No camera configured'})
        return jsonify({
            'success': True,
            'config': {
                'id': cam.id,
                'url': cam.url,
                'name': cam.name,
                'source_type': cam.source_type
            }
        })
    else:
        # POST
        data = request.get_json(silent=True) or {}
        camera_url = data.get('url') or data.get('camera_url')
        name = data.get('name')
        source_type = data.get('source_type', 'ip_camera')
        camera_id = data.get('id')
        
        if camera_id:
            cam = CameraConfig.query.get(camera_id)
        else:
            # Try to find by name if provided, otherwise first
            if name:
                cam = CameraConfig.query.filter_by(name=name).first()
            else:
                cam = CameraConfig.query.first()
        
        if not cam:
            cam = CameraConfig(url=camera_url, name=name or f"Camera {CameraConfig.query.count() + 1}", source_type=source_type)
            db.session.add(cam)
        else:
            cam.url = camera_url
            cam.name = name or cam.name
            cam.source_type = source_type
        
        db.session.commit()
        return jsonify({'success': True, 'message': 'Configuration saved successfully', 'id': cam.id})

@monitoring_bp.route('/start', methods=['POST'])
def start_monitoring():
    data = request.get_json()
    camera_id = data.get('camera_id')
    
    if not camera_id:
        return jsonify({'success': False, 'message': 'Camera ID required'}), 400
        
    cam = CameraConfig.query.get_or_404(camera_id)
    stream_manager.add_stream(cam.id, cam.url, cam.name)
    cam.enabled = True
    db.session.commit()
    return jsonify({'success': True})

@monitoring_bp.route('/stop', methods=['POST'])
def stop_monitoring():
    data = request.get_json()
    camera_id = data.get('camera_id')
    
    if camera_id:
        stream_manager.remove_stream(camera_id)
    else:
        # Stop all
        active_ids = list(stream_manager.get_all_streams().keys())
        for id in active_ids:
            stream_manager.remove_stream(id)
            
    return jsonify({'success': True})

@monitoring_bp.route('/agents', methods=['GET'])
def get_active_agents():
    """Get list of active WebSocket agent streams"""
    WS_SERVER_URL = "http://127.0.0.1:8001"
    try:
        res = requests.get(f"{WS_SERVER_URL}/stats", timeout=5)
        stats = res.json()
        agents = stats.get('clients', [])
        return jsonify({'agents': agents})
    except Exception as e:
        # If WebSocket server is not available, return empty list
        return jsonify({'agents': []})

@monitoring_bp.route('/clear-alerts', methods=['POST'])
def clear_alerts():
    """Delete all alerts from database"""
    try:
        from coreai.models import Alert
        Alert.query.delete()
        db.session.commit()
        return jsonify({'success': True, 'message': 'Alert log cleared'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
