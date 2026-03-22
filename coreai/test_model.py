#!/usr/bin/env python3
"""
Quick test to verify the ML model is working correctly
"""

import cv2
import numpy as np
import os
from cctv_tracker3 import LiveMatcher, app

print("=" * 60)
print("[TEST] Testing ML Model Integration")
print("=" * 60)

# Initialize matcher
print("\n[1] Initializing LiveMatcher...")
matcher = LiveMatcher()
print(f"✓ Suspects loaded: {list(matcher.suspect_db.keys())}")
print(f"✓ Number of suspects: {len(matcher.suspect_db)}")

if len(matcher.suspect_db) == 0:
    print("❌ ERROR: No suspects loaded! Please enroll suspects first.")
    exit(1)

# Check embedding shapes
print("\n[2] Checking embeddings...")
for suspect_name, embedding in matcher.suspect_db.items():
    print(f"✓ {suspect_name}: shape={embedding.shape}, dtype={embedding.dtype}, norm={np.linalg.norm(embedding):.4f}")

# Try to load a test image
print("\n[3] Testing face detection...")
test_suspect_dir = os.path.join("suspects", "jeki")
if os.path.exists(test_suspect_dir):
    image_files = [f for f in os.listdir(test_suspect_dir) 
                  if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp'))]
    
    if image_files:
        test_img_path = os.path.join(test_suspect_dir, image_files[0])
        print(f"✓ Testing with: {test_img_path}")
        
        img = cv2.imread(test_img_path)
        if img is None:
            print(f"❌ Failed to load image")
        else:
            faces = app.get(img)
            print(f"✓ Faces detected: {len(faces)}")
            
            if len(faces) > 0:
                face = faces[0]
                embedding = face.embedding
                embedding_norm = embedding / np.linalg.norm(embedding)
                
                print(f"✓ Face embedding shape: {embedding.shape}")
                print(f"✓ Face embedding normalized: {np.linalg.norm(embedding_norm):.4f}")
                
                # Try matching
                print("\n[4] Testing face matching...")
                for suspect_name, suspect_emb in matcher.suspect_db.items():
                    similarity = np.dot(embedding_norm, suspect_emb)
                    print(f"  Similarity with {suspect_name}: {similarity:.4f} (threshold: 0.40)")
                    
                    if similarity >= 0.40:
                        print(f"  ✓ MATCH FOUND: {suspect_name} with confidence {similarity:.4f}")
            else:
                print("❌ No faces detected in test image")
else:
    print(f"❌ Test suspect directory not found: {test_suspect_dir}")

print("\n" + "=" * 60)
print("[TEST] Model integration test complete")
print("=" * 60)
