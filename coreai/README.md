# 🛡️ CCTV Suspect Detection System - Web Application

Professional Intelligent Threat Detection Platform with Real-Time Video Monitoring and Suspect Recognition

## 📋 Features

### 🔐 Security & Authentication

- Secure login system with session management
- Role-based access control
- Professional authentication interface

### ⚙️ Configuration Management

- Support for multiple camera sources:
  - IP Cameras (HTTP Streaming)
  - CCTV Cameras (RTSP Protocol)
  - Local Webcams
- Real-time camera connection testing
- Persistent configuration storage

### 👤 Suspect Management System

- Create and manage suspect profiles
- Multi-angle photo enrollment (6 angles):
  - Frontal view
  - Left profile (90°)
  - Right profile (90°)
  - Left 45-degree angle
  - Right 45-degree angle
  - Top-down view
- Advanced image editing tools:
  - Image rotation (-45° to +45°)
  - Brightness adjustment (-100 to +100)
  - Contrast enhancement (0.5x to 2.0x)
- Automatic facial embedding generation
- Batch enrollment processing

### 📹 Live Monitoring & Detection

- Real-time video stream processing
- Automated facial detection and recognition
- Intelligent threat matching system:
  - 5-frame confirmation threshold
  - 50-frame alert cooldown period
  - 0.40 confidence threshold
  - Multiple face tracking
- Visual threat indicators:
  - Red bounding box: Confirmed threat
  - Yellow bounding box: Potential match
  - Green bounding box: Unknown person
- Real-time performance metrics:
  - FPS monitoring
  - Active tracking statistics
  - Detection log

### 📊 Comprehensive Dashboard

- System overview with key metrics
- Real-time statistics:
  - Enrolled suspects count
  - Total threat database size
  - Alert history
  - System operational status
- Quick action buttons
- System health monitoring

## 🚀 Installation & Setup

### Prerequisites

- Python 3.8 or higher
- pip package manager
- 4GB RAM minimum (8GB recommended)
- Modern web browser (Chrome, Firefox, Edge)

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Prepare Directory Structure

The application expects the following structure:

```
chumma/
├── app.py                    # Flask application
├── cctv_tracker3.py          # Detection model logic
├── requirements.txt          # Dependencies
├── camera_config.json        # Camera configuration (auto-created)
├── alerts.json              # Alert log (auto-created)
├── templates/               # HTML templates
│   ├── login.html
│   ├── dashboard.html
│   ├── configuration.html
│   ├── enrollment.html
│   └── monitoring.html
├── static/                  # Static assets
│   └── css/
│       └── style.css
├── suspects/                # Suspect profiles (auto-created)
├── suspect_embeddings/      # Facial embeddings (auto-created)
├── alerts/                  # Alert images (auto-created)
└── uploads/                 # Temporary uploads (auto-created)
```

### Step 3: Run the Application

```bash
python app.py
```

The application will start on `http://localhost:5000`

### Step 4: Login

Use default credentials:

- **Username:** admin
- **Password:** admin123

⚠️ **IMPORTANT:** Change these credentials in production!

## 🎯 Usage Workflow

### 1. Configure Camera Source

1. Navigate to **Configuration**
2. Select your camera source type:
   - IP Camera: Enter camera URL (e.g., `http://192.168.1.100:8080/video`)
   - CCTV Camera: Enter RTSP URL (e.g., `rtsp://192.168.1.100:554/stream`)
   - Local Webcam: Select and test
3. Click **Test Connection** to verify
4. Save configuration

### 2. Enroll Suspects

1. Navigate to **Suspect Management**
2. Create new suspect profile with unique name
3. Upload photos from 6 different angles:
   - Frontal
   - Left Profile (90°)
   - Right Profile (90°)
   - Left 45°
   - Right 45°
   - Top View
4. Use **Image Editor** to:
   - Rotate images for optimal positioning
   - Adjust brightness for lighting consistency
   - Enhance contrast for clarity
5. Click **Enroll All Suspects** to process embeddings

### 3. Start Live Monitoring

1. Navigate to **Live Monitoring**
2. Optionally enter custom camera URL (or use saved config)
3. Click **Start Monitoring**
4. System will display:
   - Real-time video feed
   - Detection bounding boxes
   - Live threat alerts
   - Performance statistics
5. Monitor detection log for alerts
6. Click **Stop Monitoring** to terminate

### 4. Review Dashboard

- View system statistics
- Check enrolled suspects count
- Review total alerts triggered
- Monitor system operational status

## 🎨 Professional UI/UX Features

### Design Philosophy

- **Enterprise-Grade Interface:** Clean, modern design suitable for security operations centers
- **Accessibility:** High contrast, readable typography, intuitive navigation
- **Responsiveness:** Works on desktop, tablet, and mobile devices
- **Professional Terminology:** Industry-standard security language

### Color Scheme

- Primary: Deep Purple (#667eea) - Trust and security
- Secondary: Dark Slate (#2c3e50) - Professional stability
- Success: Green (#51cf66) - Positive confirmations
- Alert: Red (#ff6b6b) - Critical threats
- Background: Light Gray (#f8f9fa) - Professional environment

### Components

- Gradient buttons with hover effects
- Smooth animations and transitions
- Status indicators and badges
- Professional cards and sections
- Real-time updating statistics

## 🔧 Configuration Options

### Detection Parameters (in `cctv_tracker3.py`)

```python
MATCH_THRESHOLD = 0.40      # Facial similarity threshold
CONFIRM_FRAMES = 5          # Frames needed for confirmation
MAX_TRACK_AGE = 30          # Frames before track expires
ALERT_COOLDOWN = 50         # Frames between re-alerts
FRAME_SKIP = 2              # Process every Nth frame
SCALE = 0.6                 # Resize factor (0.5-0.7)
MIN_FACE_AREA = 1600        # Minimum face size (pixels)
MAX_FACES = 5               # Max faces to process per frame
```

### Application Settings

Edit the Flask configuration in `app.py`:

```python
app.config['SECRET_KEY'] = 'your-secret-key'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # Max upload
DEFAULT_CREDENTIALS = {
    'username': 'admin',
    'password': 'admin123'  # Change in production!
}
```

## 📊 API Endpoints

### Authentication

- `POST /login` - User login
- `GET /logout` - User logout

### Dashboard

- `GET /api/dashboard-stats` - System statistics

### Configuration

- `POST /api/save-camera-config` - Save camera settings
- `GET /api/get-camera-config` - Retrieve camera settings
- `POST /api/test-camera-connection` - Test camera connection

### Suspects

- `GET /api/suspects` - List all suspects
- `GET /api/suspects/<name>` - Get suspect images
- `POST /api/create-suspect` - Create suspect profile
- `POST /api/upload-suspect-image/<name>` - Upload image
- `POST /api/modify-image` - Apply image transformations
- `DELETE /api/delete-suspect/<name>` - Delete suspect
- `DELETE /api/delete-image/<name>/<image>` - Delete image

### Monitoring

- `POST /api/start-monitoring` - Start detection
- `POST /api/stop-monitoring` - Stop detection
- `GET /api/monitoring-status` - Get stream status
- `GET /api/alerts` - Retrieve alert history

## 🐛 Troubleshooting

### Camera Connection Failed

1. Verify camera URL format
2. Ensure network connectivity
3. Check firewall settings
4. Test camera directly in browser

### No Faces Detected

1. Ensure adequate lighting
2. Check image quality (minimum 40x40 pixels)
3. Verify face is clearly visible
4. Try different angles

### Low Recognition Accuracy

1. Add more photos per suspect (8-12 recommended)
2. Use varied lighting conditions
3. Include multiple angles (6+ preferred)
4. Adjust MATCH_THRESHOLD in config (lower = stricter)

### Performance Issues

1. Increase FRAME_SKIP value
2. Reduce SCALE value (process smaller frames)
3. Lower MAX_FACES limit
4. Check system resources (CPU/RAM)

## 🔒 Security Recommendations

### Production Deployment

1. **Change default credentials** immediately
2. **Use HTTPS** with proper SSL certificates
3. **Set strong SECRET_KEY** for Flask sessions
4. **Implement database** for user management
5. **Add rate limiting** to prevent brute force
6. **Enable CORS protection** if needed
7. **Use environment variables** for sensitive data
8. **Implement audit logging** for all operations

### Data Privacy

1. Secure storage of facial embeddings
2. Regular backup of detection logs
3. Compliance with local privacy regulations (GDPR, CCPA, etc.)
4. Encryption of sensitive data
5. Access controls and role-based permissions

## 📝 System Logs

Alert logs are stored in `alerts.json`:

```json
[
  {
    "timestamp": "2024-01-05 14:30:45",
    "suspect": "Suspect_001",
    "similarity": 0.92,
    "track_id": "12_34",
    "image": "alerts/Suspect_001_20240105_143045.jpg"
  }
]
```

## 🎓 Technology Stack

- **Backend:** Flask 2.3.3, Python 3.8+
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Computer Vision:** OpenCV, InsightFace (ArcFace)
- **AI/ML:** ONNX Runtime, NumPy, SciPy
- **Architecture:** REST API with WebSocket-ready structure

## 📞 Support & Feedback

For issues, feature requests, or improvements, please document:

1. Steps to reproduce the issue
2. System specifications
3. Error messages or logs
4. Expected vs actual behavior

## 📄 License

This project is provided for authorized security operations use only.

## ⚖️ Legal Notice

This system is designed for legitimate security and law enforcement purposes only. Users must comply with all applicable local, state, and federal laws regarding surveillance, privacy, and facial recognition technology.

---

**Version:** 1.0  
**Last Updated:** January 2024  
**Status:** Production Ready
