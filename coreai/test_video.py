#!/usr/bin/env python3
"""
Direct video analysis test
"""

import cv2
import numpy as np
import os
from cctv_tracker3 import LiveMatcher
from collections import defaultdict
from datetime import datetime

print("=" * 60)
print("[VIDEO TEST] Analyzing Video File")
print("=" * 60)

# Initialize matcher
print("\n[1] Initializing LiveMatcher...")
matcher = LiveMatcher()
print(f"✓ Suspects loaded: {list(matcher.suspect_db.keys())}")

# Load test video
video_path = "uploads/WIN_20260107_20_42_02_Pro.mp4"
if not os.path.exists(video_path):
    print(f"❌ Video not found: {video_path}")
    exit(1)

print(f"\n[2] Opening video: {video_path}")
cap = cv2.VideoCapture(video_path)
if not cap.isOpened():
    print(f"❌ Failed to open video")
    exit(1)

# Get video properties
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

print(f"✓ Video loaded: {width}x{height} @ {fps}fps, {total_frames} frames")

print(f"\n[3] Processing video frames...")
frame_count = 0
alerts_found = []
initial_alerts = len(matcher.alerts)

while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    frame_count += 1
    frame_time = frame_count / fps
    
    # Process frame
    processed_frame = matcher.process_frame(frame.copy())
    
    # Check for new alerts
    current_alerts = len(matcher.alerts)
    if current_alerts > initial_alerts:
        new_alerts = matcher.alerts[initial_alerts:]
        for alert in new_alerts:
            alert_info = {
                'suspect': alert.get('suspect_name', 'Unknown'),
                'confidence': alert.get('confidence', 0.0),
                'frame': frame_count,
                'time': frame_time
            }
            alerts_found.append(alert_info)
            print(f"  🚨 ALERT at frame {frame_count} ({frame_time:.2f}s): {alert.get('suspect_name')} - confidence {alert.get('confidence', 0.0):.4f}")
        initial_alerts = current_alerts
    
    if frame_count % 100 == 0:
        print(f"  Processed {frame_count}/{total_frames} frames... (found {len(alerts_found)} alerts so far)")

cap.release()

print(f"\n[4] Analysis Results:")
print(f"  Total frames processed: {frame_count}")
print(f"  Total detections: {len(alerts_found)}")

if alerts_found:
    print(f"\n  Detections found:")
    for i, alert in enumerate(alerts_found, 1):
        print(f"    {i}. {alert['suspect']} - confidence {alert['confidence']:.4f} at frame {alert['frame']} ({alert['time']:.2f}s)")
else:
    print(f"  ❌ No detections found in video!")

print("\n" + "=" * 60)
