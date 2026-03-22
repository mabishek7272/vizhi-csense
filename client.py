import cv2, asyncio, websockets, argparse, time, sys

async def stream(server, token, cam_idx):
    cap = cv2.VideoCapture(cam_idx)
    cap.set(3, 640); cap.set(4, 480)
    print(f"Connecting to {server}...")
    
    async with websockets.connect(server, extra_headers={"Authorization": f"Bearer {token}"}) as ws:
        print("✅ Live! Press Ctrl+C to stop.")
        while True:
            ret, frame = cap.read()
            if not ret: continue
            _, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
            await ws.send(buf.tobytes())
            await asyncio.sleep(0.05) # ~20 FPS

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--token", required=True)
    p.add_argument("--server", default="wss://103.118.158.161/ws/stream")
    a = p.parse_args()
    try: asyncio.run(stream(a.server, a.token, 0))
    except: sys.exit(0)