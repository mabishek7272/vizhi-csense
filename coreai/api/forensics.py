from flask import Blueprint, jsonify, request, send_file
from werkzeug.utils import secure_filename
import os
import cv2
import threading
import time
from datetime import datetime
from coreai.cctv_tracker3 import LiveMatcher
from coreai.database import db
from coreai.models import ForensicJob, ForensicMatch, Suspect

# ReportLab Imports
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import io

forensics_bp = Blueprint('forensics', __name__)

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads')
FORENSIC_SHOTS = os.path.join(UPLOAD_FOLDER, 'forensic_shots')
os.makedirs(FORENSIC_SHOTS, exist_ok=True)

def forensic_worker(job_id, app):
    """Background thread to analyze video"""
    with app.app_context():
        job = db.session.get(ForensicJob, job_id)
        if not job: return
        
        job.status = 'processing'
        db.session.commit()
        
        try:
            cap = cv2.VideoCapture(job.file_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            if fps <= 0: fps = 30 # Fallback
            
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if total_frames <= 0:
                print(f"[FORENSIC ERROR] Invalid total frames: {total_frames}")
                total_frames = 1 # Prevent div by zero
            
            print(f"[DEBUG] Video opened: {total_frames} frames, {fps} FPS")
            job.total_frames = total_frames
            job.duration = total_frames / fps
            db.session.commit()
            # CRITICAL: Ensure matcher has latest suspect DB
            matcher = LiveMatcher()
            
            frame_idx = 0
            while True:
                ret, frame = cap.read()
                if not ret: 
                    break
                
                frame_idx += 1
                # Progress calculation (approx)
                if frame_idx % 100 == 0:
                    progress = min(99, int((frame_idx / total_frames) * 100))
                    job.progress = progress
                    db.session.commit()
                
                # Analyze every 15th frame for ultra-fast performance (approx 2 per sec)
                if frame_idx % 15 != 0: continue
                
                try:
                    matches = matcher.search_frame(frame)
                except Exception as ai_e:
                    print(f"[FORENSIC ERROR] AI inference failed at frame {frame_idx}: {ai_e}")
                    continue
                
                if matches:
                    print(f"[FORENSIC] Frame {frame_idx}: Found {len(matches)} matches")
                    for m in matches:
                        timestamp = frame_idx / fps
                        # Save screenshot
                        shot_name = f"match_{job_id}_{frame_idx}_{m['name']}.jpg"
                        shot_path = os.path.join(FORENSIC_SHOTS, shot_name)
                        
                        # Draw bbox on shot
                        try:
                            bbox = m['bbox']
                            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 255, 0), 2)
                            cv2.imwrite(shot_path, frame)
                            
                            match_record = ForensicMatch(
                                job_id=job.id,
                                suspect_id=m.get('suspect_id'),
                                suspect_name=m['name'],
                                confidence=m['confidence'],
                                video_timestamp=timestamp,
                                screenshot_path=shot_path
                            )
                            db.session.add(match_record)
                        except Exception as shot_e:
                            print(f"[FORENSIC ERROR] Failed to save result for {m['name']}: {shot_e}")
                
                if frame_idx % 100 == 0: # Commit less frequently for speed
                    db.session.commit()
            
            cap.release()
            job.status = 'completed'
            job.progress = 100
            db.session.commit()
            
        except Exception as e:
            print(f"[FORENSIC ERROR] {e}")
            job.status = 'failed'
            db.session.commit()

@forensics_bp.route('/upload', methods=['POST'])
def upload_video():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)
    
    # Create Job
    job = ForensicJob(filename=filename, file_path=filepath)
    db.session.add(job)
    db.session.commit()
    
    return jsonify({
        'success': True, 
        'job_id': job.id,
        'filename': filename
    })

@forensics_bp.route('/start-scan/<int:job_id>', methods=['POST'])
def start_scan(job_id):
    from flask import current_app
    app = current_app._get_current_object()
    
    thread = threading.Thread(target=forensic_worker, args=(job_id, app))
    thread.start()
    
    return jsonify({'success': True, 'message': 'Analysis started'})

@forensics_bp.route('/status/<int:job_id>', methods=['GET'])
def get_status(job_id):
    job = ForensicJob.query.get_or_404(job_id)
    return jsonify({
        'status': job.status,
        'progress': job.progress,
        'matches_count': len(job.matches)
    })

@forensics_bp.route('/results/<int:job_id>', methods=['GET'])
def get_results(job_id):
    job = ForensicJob.query.get_or_404(job_id)
    # Sort matches by timestamp
    matches = ForensicMatch.query.filter_by(job_id=job_id).order_by(ForensicMatch.video_timestamp.asc()).all()
    
    return jsonify({
        'filename': job.filename,
        'duration': job.duration,
        'matches': [{
            'id': m.id,
            'suspect': m.suspect_name,
            'confidence': m.confidence,
            'time': m.video_timestamp,
            'screenshot': f"/api/forensics/screenshot/{m.id}"
        } for m in matches]
    })

@forensics_bp.route('/screenshot/<int:match_id>')
def serve_screenshot(match_id):
    m = ForensicMatch.query.get_or_404(match_id)
    if os.path.exists(m.screenshot_path):
        return send_file(m.screenshot_path)
    return jsonify({'error': 'File not found'}), 404

@forensics_bp.route('/video/<int:job_id>')
def serve_video(job_id):
    job = ForensicJob.query.get_or_404(job_id)
    return send_file(job.file_path)

@forensics_bp.route('/export/<int:job_id>')
def export_report(job_id):
    """Generate and return PDF report"""
    job = ForensicJob.query.get_or_404(job_id)
    matches = ForensicMatch.query.filter_by(job_id=job_id).order_by(ForensicMatch.video_timestamp.asc()).all()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()

    # Title
    elements.append(Paragraph(f"FORENSIC ANALYSIS REPORT", styles['Title']))
    elements.append(Paragraph(f"Case File: {job.filename}", styles['Heading2']))
    elements.append(Paragraph(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
    elements.append(Spacer(1, 12))

    # Summary
    elements.append(Paragraph(f"Summary", styles['Heading3']))
    summary_data = [
        ["Total Duration", f"{job.duration:.2f} sec"],
        ["Total Frames", str(job.total_frames)],
        ["Evidence Matches", str(len(matches))],
        ["Status", job.status.upper()]
    ]
    t = Table(summary_data, colWidths=[2*inch, 4*inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (0,-1), colors.lightgrey),
        ('TEXTCOLOR', (0,0), (-1,-1), colors.black),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 12),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 24))

    # Evidence Table
    if matches:
        elements.append(Paragraph(f"Identified Subjects", styles['Heading3']))
        data = [["Timestamp", "Suspect Name", "Confidence", "ID"]]
        for m in matches:
            minutes = int(m.video_timestamp // 60)
            seconds = int(m.video_timestamp % 60)
            time_str = f"{minutes}:{seconds:02d}"
            
            data.append([
                time_str,
                m.suspect_name,
                f"{m.confidence:.2f}",
                str(m.suspect_id) if m.suspect_id else "N/A"
            ])
            
        table = Table(data, colWidths=[1.5*inch, 2.5*inch, 1.5*inch, 1.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.grey),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0,0), (-1,0), 12),
            ('BACKGROUND', (0,1), (-1,-1), colors.beige),
            ('GRID', (0,0), (-1,-1), 1, colors.black)
        ]))
        elements.append(table)
    else:
        elements.append(Paragraph("No matches found during analysis.", styles['Normal']))

    doc.build(elements)
    buffer.seek(0)
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"Forensic_Report_{job.filename}.pdf",
        mimetype='application/pdf'
    )
