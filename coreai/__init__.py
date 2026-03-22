from flask import Flask
from flask_cors import CORS
from flask_migrate import Migrate
from coreai.database import db
from coreai.api.auth import auth_bp
from coreai.api.suspects import suspects_bp
from coreai.api.monitoring import monitoring_bp
import os

def create_app():
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = 'dev-secret-key' # Use env var in prod
    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, '../vizhi.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['UPLOAD_FOLDER'] = os.path.join(basedir, 'uploads')
    
    # Ensure upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Initialize extensions
    CORS(app, resources={r"/api/*": {"origins": "*"}}) # Allow all origins for dev
    db.init_app(app)
    Migrate(app, db)
    
    # Register Blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(suspects_bp, url_prefix='/api')
    app.register_blueprint(monitoring_bp, url_prefix='/api/monitoring')
    
    from coreai.api.dashboard import dashboard_bp
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
    
    from coreai.api.trace import trace_bp
    app.register_blueprint(trace_bp, url_prefix='/api')

    from coreai.api.forensics import forensics_bp
    app.register_blueprint(forensics_bp, url_prefix='/api/forensics')

    return app
