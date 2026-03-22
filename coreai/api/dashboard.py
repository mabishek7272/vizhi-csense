from flask import Blueprint, jsonify
from coreai.models import Suspect, Alert, User, SuspectImage
from coreai.services.stream_manager import stream_manager
from coreai.database import db
import os

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/stats', methods=['GET'])
def get_stats():
    # Database counts
    suspect_count = Suspect.query.count()
    # Check for suspects with at least one image/embedding
    enrolled_count = Suspect.query.join(SuspectImage).filter(SuspectImage.embedding_path != None).distinct().count()
    alert_count = Alert.query.count()
    
    # Recent alerts
    recent_alerts = db.session.query(Alert, Suspect.category).outerjoin(
        Suspect, Alert.suspect_id == Suspect.id
    ).order_by(Alert.timestamp.desc()).limit(15).all()
    
    recent_alerts_data = []
    for a, category in recent_alerts:
        recent_alerts_data.append({
            'suspect': a.suspect_name,
            'category': category or 'suspect',
            'camera': a.camera_id or 'Main Cam',
            'timestamp': a.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'confidence': a.confidence,
            'image_url': f"/api/alerts/{os.path.basename(a.frame_image_path)}" if a.frame_image_path else None
        })
    
    # Check overall system status
    active_streams = stream_manager.get_all_streams()
    system_status = 'Operational' if len(active_streams) > 0 else 'Offline'
    
    return jsonify({
        'total_suspects': suspect_count,
        'enrolled_suspects': enrolled_count,
        'total_alerts': alert_count,
        'system_status': system_status,
        'recent_alerts': recent_alerts_data
    })
