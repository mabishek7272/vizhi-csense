"""
Minimal Flask app to test Configuration Page and API Routes
No AI dependencies - just authentication, config save, token generation
"""

from flask import Flask, render_template, jsonify, request, redirect, url_for, session
from functools import wraps
import json
import os
from datetime import datetime
import jwt

app = Flask(__name__)
app.secret_key = 'super_secret_key_vfocus_ai_2024'

# Config paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, 'config.json')
ALERTS_FILE = os.path.join(BASE_DIR, 'alerts.json')
JWT_SECRET = "vfocusai_secret_key_2024"

# Ensure files exist
for f in [CONFIG_FILE, ALERTS_FILE]:
    if not os.path.exists(f):
        with open(f, 'w') as fp:
            json.dump([], fp)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    return redirect(url_for('configuration'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form.get('username') == 'admin' and request.form.get('password') == 'admin123':
            session['logged_in'] = True
            return redirect(url_for('configuration'))
        return "Invalid credentials", 401
    return '''
        <form method="post">
            <input name="username" placeholder="Username">
            <input name="password" type="password" placeholder="Password">
            <button type="submit">Login</button>
        </form>
    '''

@app.route('/configuration')
@login_required
def configuration():
    return render_template('configuration.html')

# --- API Routes ---

@app.route('/api/save_config', methods=['POST'])
@login_required
def save_config():
    try:
        data = request.json
        if isinstance(data, dict):
            # Read existing
            try:
                with open(CONFIG_FILE, 'r') as f:
                    existing = json.load(f)
            except:
                existing = []
            
            # Update or Add
            found = False
            for i, cam in enumerate(existing):
                if cam.get('id') == data.get('id'):
                    existing[i] = data
                    found = True
                    break
            if not found:
                existing.append(data)
            
            with open(CONFIG_FILE, 'w') as f:
                json.dump(existing, f, indent=4)
        else:
            with open(CONFIG_FILE, 'w') as f:
                json.dump(data, f, indent=4)
             
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/get_config')
@login_required
def get_config():
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r') as f:
                return jsonify(json.load(f))
        return jsonify([])
    except:
        return jsonify([])

@app.route('/api/generate-token', methods=['POST'])
@login_required
def generate_token_route():
    try:
        data = request.get_json() or {}
        client_id = data.get('client_id', f"agent_{int(datetime.now().timestamp())}")
        
        # Generate JWT token
        payload = {
            'client_id': client_id,
            'camera_name': data.get('camera_name', 'Agent'),
            'iat': datetime.now().timestamp(),
            'exp': datetime.now().timestamp() + (24 * 3600)  # 24 hours
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm='HS256')
        
        return jsonify({'success': True, 'token': token})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/monitoring/clear-alerts', methods=['POST'])
@app.route('/api/clear-alerts', methods=['POST'])
@login_required
def clear_alerts():
    try:
        with open(ALERTS_FILE, 'w') as f:
            json.dump([], f)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

if __name__ == '__main__':
    print("Starting Flask test server on http://localhost:5000")
    print("Login with admin/admin123")
    app.run(host='0.0.0.0', port=5000, debug=True)
