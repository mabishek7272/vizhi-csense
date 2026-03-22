#!/usr/bin/env python3
"""
Direct test of ffmpeg MP4 conversion to diagnose video playback issues.
"""
import subprocess
import os
import sys

# Test that imageio-ffmpeg is available
try:
    import imageio_ffmpeg
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    print(f"✓ imageio-ffmpeg found: {ffmpeg_exe}")
except Exception as e:
    print(f"✗ imageio-ffmpeg not available: {e}")
    sys.exit(1)

# Test ffmpeg basic functionality
print("\nTesting ffmpeg version...")
result = subprocess.run([ffmpeg_exe, '-version'], capture_output=True, text=True, timeout=10)
if result.returncode == 0:
    print("✓ ffmpeg is working")
    print(f"  {result.stdout.split(chr(10))[0]}")
else:
    print(f"✗ ffmpeg error: {result.stderr}")
    sys.exit(1)

# Test conversion codecs
print("\nTesting available codecs...")
codecs_to_test = ['libx264', 'libopenh264', 'h264', 'mpeg4']
for codec in codecs_to_test:
    cmd = [
        ffmpeg_exe,
        '-hide_banner',
        '-loglevel', 'error',
        '-f', 'lavfi',
        '-i', 'color=c=black:s=320x240:d=1',
        '-f', 'lavfi',
        '-i', 'anullsrc=r=44100:cl=mono:d=1',
        '-c:v', codec,
        '-c:a', 'aac',
        '-f', 'null',
        '-',
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    status = "✓" if result.returncode == 0 else "✗"
    print(f"  {status} {codec}")

# Find existing AVI files in output/
output_dir = 'output'
avi_files = [f for f in os.listdir(output_dir) if f.endswith('.avi')] if os.path.exists(output_dir) else []

if avi_files:
    print(f"\nFound {len(avi_files)} AVI file(s) to test conversion...")
    avi_path = os.path.join(output_dir, avi_files[0])
    test_mp4 = os.path.join(output_dir, f"test_convert_{avi_files[0].rsplit('.', 1)[0]}.mp4")
    
    print(f"  Input:  {avi_path}")
    print(f"  Output: {test_mp4}")
    
    # Test conversion with libx264
    cmd = [
        ffmpeg_exe,
        '-hide_banner',
        '-loglevel', 'error',
        '-y',
        '-i', avi_path,
        '-an',
        '-c:v', 'libx264',
        '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart',
        '-preset', 'veryfast',
        '-crf', '23',
        test_mp4,
    ]
    
    print(f"\n  Converting with libx264...")
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    
    if result.returncode == 0 and os.path.exists(test_mp4):
        file_size = os.path.getsize(test_mp4)
        print(f"  ✓ Conversion successful! ({file_size} bytes)")
        
        # Check if it's a valid MP4
        with open(test_mp4, 'rb') as f:
            head = f.read(32)
            if b'ftyp' in head:
                print("  ✓ Output is a valid MP4 container (ftyp found)")
            else:
                print("  ✗ Output is NOT a valid MP4 container (ftyp missing)")
                print(f"    First 32 bytes: {head[:32]}")
    else:
        print(f"  ✗ Conversion failed!")
        if result.stderr:
            print(f"    stderr: {result.stderr[:500]}")
        if result.stdout:
            print(f"    stdout: {result.stdout[:500]}")
else:
    print(f"\n✗ No AVI files found in {output_dir}/ to test conversion")

print("\n--- Test Complete ---")
