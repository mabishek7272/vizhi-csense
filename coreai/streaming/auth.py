"""
Token-based authentication for WebSocket streaming
"""

import os
import jwt
from datetime import datetime, timedelta
from typing import Optional

# Secret key for JWT (should be in .env in production)
JWT_SECRET = os.getenv('WS_TOKEN_SECRET', 'CHANGE_ME_IN_PRODUCTION_12345')
JWT_ALGORITHM = 'HS256'
TOKEN_EXPIRY_HOURS = 24


def generate_stream_token(client_id: str, camera_name: str = "Unknown") -> str:
    """
    Generate a JWT token for a streaming client
    
    Args:
        client_id: Unique identifier for the client
        camera_name: Human-readable camera name
    
    Returns:
        JWT token string
    """
    payload = {
        'client_id': client_id,
        'camera_name': camera_name,
        'exp': datetime.utcnow() + timedelta(hours=TOKEN_EXPIRY_HOURS),
        'iat': datetime.utcnow()
    }
    
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token


def verify_stream_token(token: str) -> Optional[dict]:
    """
    Verify and decode a JWT token
    
    Args:
        token: JWT token string
    
    Returns:
        Decoded payload if valid, None if invalid
    """
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        print("Token expired")
        return None
    except jwt.InvalidTokenError:
        print("Invalid token")
        return None


def extract_token_from_header(auth_header: Optional[str]) -> Optional[str]:
    """
    Extract Bearer token from Authorization header
    
    Args:
        auth_header: Authorization header value
    
    Returns:
        Token string if valid format, None otherwise
    """
    if not auth_header:
        return None
    
    if not auth_header.startswith("Bearer "):
        return None
    
    return auth_header[7:]  # Remove "Bearer " prefix
