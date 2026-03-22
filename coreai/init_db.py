import os
import sys

# Add parent directory to path for imports to allow 'coreai' package import
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from flask import Flask
from coreai.database import db
from coreai.models import User, Suspect, SuspectImage, Alert, CameraConfig, AuditLog

def create_app():
    app = Flask(__name__)
    # Use absolute path for DB to avoid confusion
    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'vizhi.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    db.init_app(app)
    return app

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        print("Database initialized successfully!")
        
        # Check if we need to seed admin
        if not User.query.filter_by(username='admin').first():
            print("Seeding admin user...")
            # In a real app we'd hash this, but for now matching the existing plain text or using a placeholder hash
            # The plan mentioned bcrypt, so let's use it if available, else placeholder
            try:
                import bcrypt
                salt = bcrypt.gensalt()
                hashed = bcrypt.hashpw(b'admin123', salt)
                admin = User(username='admin', password_hash=hashed.decode('utf-8'), role='admin')
            except ImportError:
                print("Bcrypt not found, using plain text (NOT SECURE)")
                admin = User(username='admin', password_hash='admin123', role='admin')
                
            db.session.add(admin)
            db.session.commit()
            print("Admin user created.")
