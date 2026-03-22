import os
import sys

# Add parent directory to path for imports to allow 'coreai' package import
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from coreai.database import db
from coreai.models import User
import bcrypt
from flask import Flask

def create_simple_app():
    """Create a minimal Flask app for database operations"""
    app = Flask(__name__)
    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'vizhi.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)
    return app

def seed_users():
    app = create_simple_app()
    with app.app_context():
        # Ensure tables exist
        db.create_all()
        
        users = [
            {'email': 'kg1@vizhi@amgi.com', 'pass': 'Pass@12345', 'role': 'superadmin'},
            {'email': 'kg2@vizhi@amgi.com', 'pass': 'Pass@12345', 'role': 'admin'},
            {'email': 'kg3@vizhi@amgi.com', 'pass': 'Pass@12345', 'role': 'user'}
        ]

        print("Seeding users...")
        
        for u in users:
            # Check if exists
            existing = User.query.filter_by(username=u['email']).first()
            if existing:
                print(f"User {u['email']} already exists. Updating password/role.")
                # Update logic if needed, or just skip. Let's update.
                salt = bcrypt.gensalt()
                existing.password_hash = bcrypt.hashpw(u['pass'].encode('utf-8'), salt).decode('utf-8')
                existing.role = u['role']
            else:
                salt = bcrypt.gensalt()
                hashed = bcrypt.hashpw(u['pass'].encode('utf-8'), salt).decode('utf-8')
                new_user = User(username=u['email'], password_hash=hashed, role=u['role'])
                db.session.add(new_user)
                print(f"Created {u['role']}: {u['email']}")
        
        db.session.commit()
        print("Done!")

if __name__ == "__main__":
    seed_users()
