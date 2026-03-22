from flask import Flask, render_template, Response, jsonify, request, redirect, url_for, session
from functools import wraps
import cv2
import json
import os
import logging
from datetime import datetime
# Import existing logic (assuming these exist on server)
from coreai.cctv_tracker3 import LiveMatcher, SuspectEnroller
from coreai.streaming.auth import generate_stream_token

app = Flask(__name__)
app.secret_key = 'super_secret_key_vfocus_ai_2024'

# --- CONFIG ---
# Use absolute paths or relative to app root
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, 'config.json')
ALERTS_FILE = os.path.join(BASE_DIR, 'alerts.json')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Ensure Config Exists
if not os.path.exists(CONFIG_FILE):
    with open(CONFIG_FILE, 'w') as f: json.dump([], f)
if not os.path.exists(ALERTS_FILE):
    with open(ALERTS_FILE, 'w') as f: json.dump([], f)

# Global Matcher
matcher_instance = None

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session: return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
@login_required
def index(): return redirect(url_for('dashboard'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form.get('username') == 'admin' and request.form.get('password') == 'admin123':
            session['logged_in'] = True
            return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard(): return render_template('dashboard.html')

@app.route('/configuration')
@login_required
def configuration(): return render_template('configuration.html')

@app.route('/monitor')
@login_required
def monitor(): return render_template('monitor.html')

# --- API ROUTES ---

@app.route('/api/save_config', methods=['POST'])
@login_required
def save_config():
    try:
        data = request.json
        # Convert single camera object to list if needed
        if isinstance(data, dict):
            # Read existing
            try:
                with open(CONFIG_FILE, 'r') as f: existing = json.load(f)
            except: existing = []
            
            # Update or Add
            found = False
            for i, cam in enumerate(existing):
                if cam.get('id') == data.get('id'):
                    existing[i] = data
                    found = True
                    break
            if not found: existing.append(data)
            
            with open(CONFIG_FILE, 'w') as f: json.dump(existing, f, indent=4)
        else:
             # If it's a list (bulk save)
             with open(CONFIG_FILE, 'w') as f: json.dump(data, f, indent=4)
             
        # Restart Matcher logic here if needed
        global matcher_instance
        if matcher_instance:
             # Simplest way: stop it, next request to /video_feed or background thread will restart
             try: matcher_instance.stop() 
             except: pass
             matcher_instance = None 
             
        return jsonify({'success': True})
    except Exception as e:
        logger.error(f"Save Config Error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/get_config')
@login_required
def get_config():
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r') as f: return jsonify(json.load(f))
        return jsonify([])
    except: return jsonify([])

@app.route('/api/generate-token', methods=['POST'])
@login_required
def generate_token_route():
    try:
        data = request.get_json() or {}
        client_id = data.get('client_id', f"agent_{int(datetime.now().timestamp())}")
        token = generate_stream_token(client_id, "Agent")
        return jsonify({'success': True, 'token': token})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/monitoring/clear-alerts', methods=['POST'])
@app.route('/api/clear-alerts', methods=['POST'])
@login_required
def clear_alerts():
    try:
        with open(ALERTS_FILE, 'w') as f: json.dump([], f)
        global matcher_instance
        if matcher_instance: matcher_instance.recent_alerts = []
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# Start App
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
