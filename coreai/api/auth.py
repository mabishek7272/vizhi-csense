from flask import Blueprint, request, jsonify
from coreai.database import db
from coreai.models import User
import bcrypt
import jwt
from datetime import datetime, timedelta
import os

auth_bp = Blueprint('auth', __name__)
# In production, use environment variable
SECRET_KEY = 'your-secret-key-change-in-production'

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({'success': False, 'message': 'Username and password required'}), 400

    user = User.query.filter_by(username=username).first()

    if not user:
        return jsonify({'success': False, 'message': 'Invalid credentials'}), 401

    # Verify password
    # Try bcrypt first, fallback to mismatch if plain text (for migration safety)
    try:
        if bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
            # Password valid
            pass
        else:
            return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
    except ValueError:
        # Legacy plain text check (if any)
        if user.password_hash == password:
             # Ideally upgrade hash here
             pass
        else:
            return jsonify({'success': False, 'message': 'Invalid credentials'}), 401

    # Generate JWT
    token = jwt.encode({
        'user_id': user.id,
        'username': user.username,
        'role': user.role,
        'exp': datetime.utcnow() + timedelta(hours=24)
    }, SECRET_KEY, algorithm='HS256')

    return jsonify({
        'success': True,
        'token': token,
        'user': {
            'username': user.username,
            'role': user.role
        }
    })

@auth_bp.route('/verify-token', methods=['GET'])
def verify_token():
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return jsonify({'success': False, 'message': 'Missing token'}), 401
    
    token = auth_header.split(' ')[1]
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        return jsonify({'success': True, 'user': payload})
    except jwt.ExpiredSignatureError:
        return jsonify({'success': False, 'message': 'Token expired'}), 401
    except jwt.InvalidTokenError:
        return jsonify({'success': False, 'message': 'Invalid token'}), 401
