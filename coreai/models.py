from coreai.database import db
from datetime import datetime
import json

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), default='admin')  # admin, operator, viewer
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Suspect(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(20), default='suspect') # 'suspect', 'vip'
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    images = db.relationship('SuspectImage', backref='suspect', lazy=True, cascade="all, delete-orphan")
    alerts = db.relationship('Alert', backref='suspect_ref', lazy=True)

class SuspectImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    suspect_id = db.Column(db.Integer, db.ForeignKey('suspect.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    angle = db.Column(db.String(50), default='frontal')
    embedding_path = db.Column(db.String(512)) # Path to .npy file
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    suspect_name = db.Column(db.String(100)) 
    suspect_id = db.Column(db.Integer, db.ForeignKey('suspect.id'), nullable=True)
    confidence = db.Column(db.Float)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    frame_image_path = db.Column(db.String(512))
    camera_id = db.Column(db.String(100)) # Can be 'CAM-01', 'Webcam', etc.
    acknowledged = db.Column(db.Boolean, default=False)

class CameraConfig(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), default='Camera 1')
    url = db.Column(db.String(512), nullable=False)
    source_type = db.Column(db.String(50), default='ip_camera') # ip_camera, rtsp, webcam
    enabled = db.Column(db.Boolean, default=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class ForensicJob(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    status = db.Column(db.String(20), default='pending') # pending, processing, completed, failed
    progress = db.Column(db.Integer, default=0)
    total_frames = db.Column(db.Integer, default=0)
    duration = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    matches = db.relationship('ForensicMatch', backref='job', lazy=True, cascade="all, delete-orphan")

class ForensicMatch(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey('forensic_job.id'), nullable=False)
    suspect_id = db.Column(db.Integer, db.ForeignKey('suspect.id'), nullable=True)
    suspect_name = db.Column(db.String(100))
    confidence = db.Column(db.Float)
    video_timestamp = db.Column(db.Float) # Seconds into the video
    screenshot_path = db.Column(db.String(512))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
