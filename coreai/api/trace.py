from flask import Blueprint, jsonify
from coreai.models import Alert
from coreai.database import db

trace_bp = Blueprint('trace', __name__)

@trace_bp.route('/suspects/<int:suspect_id>/trace', methods=['GET'])
def get_suspect_trace(suspect_id):
    """
    Get a timeline of where the suspect was seen.
    Returns list of alerts with timestamps and confidence.
    """
    alerts = Alert.query.filter_by(suspect_id=suspect_id).order_by(Alert.timestamp.desc()).all()
    
    trace_data = []
    for alert in alerts:
        trace_data.append({
            'timestamp': alert.timestamp.isoformat(),
            'camera': alert.camera_id,
            'confidence': alert.confidence,
            'image_path': alert.frame_image_path
        })
        
    return jsonify({
        'success': True,
        'trace': trace_data
    })
