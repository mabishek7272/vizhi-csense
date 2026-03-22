from flask import Blueprint, request, jsonify, current_app
from coreai.database import db
from coreai.models import Suspect, SuspectImage
from coreai.cctv_tracker3 import analysis_app
from werkzeug.utils import secure_filename
import numpy as np
import cv2
import os
import shutil

suspects_bp = Blueprint('suspects', __name__)

ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp'}

def allowed_file(filename):
    return os.path.splitext(filename)[1].lower() in ALLOWED_EXTENSIONS

@suspects_bp.route('/suspects', methods=['GET'])
def get_suspects():
    suspects = Suspect.query.all()
    result = []
    for s in suspects:
        result.append({
            'id': s.id,
            'name': s.name,
            'category': s.category,
            'notes': s.notes,
            'image_count': len(s.images),
            'enrolled': any(img.embedding_path for img in s.images),
            'created_at': s.created_at.isoformat()
        })
    return jsonify({'success': True, 'data': result})

@suspects_bp.route('/suspects', methods=['POST'])
def create_suspect():
    data = request.form
    name = data.get('name')
    category = data.get('category', 'suspect')
    notes = data.get('notes', '')
    
    print(f"[DEBUG] Creating suspect: name={name}, category={category}")
    if not name:
        print("[DEBUG] Name missing")
        return jsonify({'success': False, 'message': 'Name required'}), 400
        
    # Check if exists
    if Suspect.query.filter_by(name=name).first():
        return jsonify({'success': False, 'message': 'Suspect already exists'}), 400
        
    new_suspect = Suspect(name=name, category=category, notes=notes)
    db.session.add(new_suspect)
    db.session.commit()
    
    # Create directory
    suspect_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'suspects', secure_filename(name))
    os.makedirs(suspect_dir, exist_ok=True)
    
    return jsonify({'success': True, 'message': f'{category.upper()} profile created', 'id': new_suspect.id})

@suspects_bp.route('/validate-face', methods=['POST'])
def validate_face():
    """Validate if an image contains a clear face before permanent saving"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file part'}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No selected file'}), 400
        
    try:
        # Read image from memory
        file_bytes = np.frombuffer(file.read(), np.uint8)
        img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
        
        if img is None:
            return jsonify({'success': False, 'message': 'Invalid image format'}), 400
            
        if analysis_app is None:
             return jsonify({'success': False, 'message': 'AI Model not loaded'}), 500

        faces = analysis_app.get(img)
        
        if not faces:
            return jsonify({'success': False, 'message': 'No face detected'}), 400
        
        if len(faces) > 1:
            return jsonify({'success': False, 'message': 'Multiple faces detected. Please upload an image with only one person.'}), 400

        # Check quality (basic)
        face = faces[0]
        bbox = face.bbox
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        
        if width < 80 or height < 80:
            return jsonify({'success': False, 'message': 'Face too small or low resolution. Please use a clearer HD image.'}), 400

        return jsonify({'success': True, 'message': 'Valid face detected'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@suspects_bp.route('/suspects/<int:suspect_id>/images', methods=['POST'])
def upload_suspect_image(suspect_id):
    print(f"[DEBUG] Uploading image for suspect_id: {suspect_id}")
    suspect = Suspect.query.get_or_404(suspect_id)
    
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file part'}), 400
        
    file = request.files['file']
    angle = request.form.get('angle', 'frontal')
    
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No selected file'}), 400
        
    if file and allowed_file(file.filename):
        filename = secure_filename(f"{angle}_{file.filename}")
        suspect_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'suspects', secure_filename(suspect.name))
        os.makedirs(suspect_dir, exist_ok=True)
        file_path = os.path.join(suspect_dir, filename)
        
        file.save(file_path)
        
        # Save to DB
        new_image = SuspectImage(
            suspect_id=suspect.id,
            filename=filename,
            file_path=file_path,
            angle=angle
        )
        db.session.add(new_image)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Image uploaded'})
        
    return jsonify({'success': False, 'message': 'Invalid file type'}), 400

@suspects_bp.route('/suspects/<int:suspect_id>', methods=['DELETE'])
def delete_suspect(suspect_id):
    suspect = Suspect.query.get_or_404(suspect_id)
    name = suspect.name
    
    # Delete database record (cascade deletes images)
    db.session.delete(suspect)
    db.session.commit()
    
    # Delete files
    suspect_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'suspects', secure_filename(name))
    if os.path.exists(suspect_dir):
        shutil.rmtree(suspect_dir)
        
    return jsonify({'success': True, 'message': 'Suspect deleted'})

@suspects_bp.route('/enroll', methods=['POST'])
def enroll_suspects():
    """Trigger suspect enrollment (generate embeddings)"""
    try:
        from coreai.cctv_tracker3 import SuspectEnroller
        
        # Ensure directories exist
        # We need to make sure we point to the right dirs relative to where cctv_tracker3 expects them
        # cctv_tracker3 uses constants. Let's rely on it finding the files if we put them in the right place.
        # But we might need to be careful about Current Working Directory.
        
        enroller = SuspectEnroller()
        enroller.enroll_all_suspects()
        
        # Trigger reload in all active streams
        from coreai.services.stream_manager import stream_manager
        streams = stream_manager.get_all_streams()
        for s_id, stream in streams.items():
            if hasattr(stream, 'matcher'):
                stream.matcher._load_suspects_from_db()
                print(f"[DEBUG] Reloaded suspects for stream: {stream.name}")

        return jsonify({
            'success': True, 
            'message': f'Enrollment complete: {enroller.enrolled_count} suspects enrolled'
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

