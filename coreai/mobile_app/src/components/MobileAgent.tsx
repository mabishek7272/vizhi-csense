import { useRef, useEffect, useState } from 'react';
import axios from 'axios';
import { AlertTriangle, Play, Pause, RotateCcw, Camera } from 'lucide-react';
import '../mobile.css';

interface MobileAgentProps {
    apiUrl: string;
}

export default function MobileAgent({ apiUrl }: MobileAgentProps) {
    const videoRef = useRef<HTMLVideoElement>(null);
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const [isScanning, setIsScanning] = useState(false);
    const [stream, setStream] = useState<MediaStream | null>(null);
    const [detections, setDetections] = useState<any[]>([]);
    const [lastFrameTime, setLastFrameTime] = useState(0);
    const [activeAlert, setActiveAlert] = useState<any | null>(null);
    const [facingMode, setFacingMode] = useState<'user' | 'environment'>('environment');

    // 1. Initialize Camera
    const startCamera = async () => {
        if (stream) {
            stream.getTracks().forEach(track => track.stop());
        }
        try {
            const mediaStream = await navigator.mediaDevices.getUserMedia({
                video: {
                    facingMode: facingMode,
                    width: { ideal: 1920 },
                    height: { ideal: 1080 }
                },
                audio: false
            });
            setStream(mediaStream);
            if (videoRef.current) {
                videoRef.current.srcObject = mediaStream;
            }
        } catch (err) {
            console.error("Camera Error:", err);
            // alert("Could not access camera. Check permissions.");
        }
    };

    const stopCamera = () => {
        if (stream) {
            stream.getTracks().forEach(track => track.stop());
            setStream(null);
        }
        setIsScanning(false);
    };

    const toggleCamera = () => {
        setFacingMode(prev => prev === 'user' ? 'environment' : 'user');
    };

    // Restart camera when facingMode changes
    useEffect(() => {
        startCamera();
        return () => stopCamera();
    }, [facingMode]);

    // 2. Detection Loop
    useEffect(() => {
        let animationFrameId: number | undefined;

        const processFrame = async () => {
            if (!isScanning || !videoRef.current || !canvasRef.current) return;

            const now = Date.now();
            if (now - lastFrameTime < 1500) { // Check every 1.5 seconds
                animationFrameId = requestAnimationFrame(processFrame);
                return;
            }

            const video = videoRef.current;
            const canvas = canvasRef.current;
            const ctx = canvas.getContext('2d');

            if (ctx && video.readyState === video.HAVE_ENOUGH_DATA) {
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;
                ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

                canvas.toBlob(async (blob) => {
                    if (!blob) return;

                    const fd = new FormData();
                    fd.append('frame', blob, 'capture.jpg');

                    try {
                        const res = await axios.post(`${apiUrl}/analyze-frame`, fd, {
                            headers: { 'Content-Type': 'multipart/form-data' }
                        });

                        const alerts = res.data.alerts || [];
                        if (alerts.length > 0) {
                            const topAlert = alerts[0];

                            // Visual Pop-up
                            setActiveAlert({
                                ...topAlert,
                                time: new Date().toLocaleTimeString()
                            });
                            // Auto-hide popup
                            setTimeout(() => setActiveAlert(null), 4000);

                            setDetections(curr => [
                                { ...topAlert, time: new Date().toLocaleTimeString() },
                                ...curr.slice(0, 9)
                            ]);
                        }
                    } catch (error) {
                        console.error("Frame analysis failed", error);
                    }
                }, 'image/jpeg', 0.7);

                setLastFrameTime(now);
            }

            animationFrameId = requestAnimationFrame(processFrame);
        };

        if (isScanning) {
            processFrame();
        } else if (animationFrameId !== undefined) {
            cancelAnimationFrame(animationFrameId);
        }

        return () => {
            if (animationFrameId !== undefined) cancelAnimationFrame(animationFrameId);
        };
    }, [isScanning, lastFrameTime, apiUrl]);

    return (
        <div className="app-container p-0 flex flex-col h-full bg-black">
            {/* VIEWPORT (Bigger 3:4 Aspect Ratio) */}
            <div className="relative w-full h-[65vh] bg-gray-900 overflow-hidden shadow-2xl border-b-4 border-gold">
                <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    className={`w-full h-full object-cover ${facingMode === 'user' ? 'scale-x-[-1]' : ''}`}
                />

                {/* SCANNER OVERLAY */}
                <div className="absolute inset-0 pointer-events-none">
                    <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-gold to-transparent opacity-50 animate-scan-line"></div>
                    <div className="absolute top-4 left-4 p-2 bg-black/60 rounded backdrop-blur-sm border border-gold/30">
                        <div className="text-[10px] font-mono text-gold mb-1">LIVE FEED</div>
                        <div className="text-xs text-white uppercase tracking-widest font-bold">
                            {facingMode === 'user' ? 'FRONT CAM' : 'MAIN CAM'}
                        </div>
                    </div>
                </div>

                {/* POP-UP ALERT */}
                {activeAlert && (
                    <div className="absolute top-20 left-4 right-4 bg-red-600/90 text-white p-4 rounded-xl shadow-lg border border-red-400 animate-in fade-in zoom-in slide-in-from-top-4 backdrop-blur-md">
                        <div className="flex items-center gap-3">
                            <div className="p-2 bg-white/20 rounded-full animate-pulse">
                                <AlertTriangle size={24} className="text-white" />
                            </div>
                            <div>
                                <h3 className="font-black text-lg uppercase tracking-tight">SUSPECT MATCH!</h3>
                                <p className="text-sm font-medium opacity-90">{activeAlert.name || 'Unknown Subject'}</p>
                            </div>
                        </div>
                    </div>
                )}
            </div>

            {/* CONTROLS */}
            <div className="flex-1 bg-[#050505] p-6 flex flex-col">
                <div className="flex justify-between items-center mb-6">
                    <button
                        onClick={() => setIsScanning(!isScanning)}
                        className={`action-btn flex-1 mr-4 flex items-center justify-center gap-2 ${isScanning ? 'bg-red-600 border-red-500' : 'bg-gold text-black'}`}
                    >
                        {isScanning ? <Pause fill="white" size={20} /> : <Play fill="black" size={20} />}
                        {isScanning ? 'STOP SENSOR' : 'ACTIVATE'}
                    </button>

                    <button
                        onClick={toggleCamera}
                        className="bg-gray-800 text-gold border border-gray-700 w-14 h-14 rounded-full flex items-center justify-center shadow-lg active:scale-95 transition-all"
                    >
                        <RotateCcw size={24} />
                    </button>
                </div>

                {/* LOGS */}
                <h3 className="text-xs font-bold text-gray-500 uppercase mb-3 pl-1">Recent Detections</h3>
                <div className="flex-1 bg-[#111] border border-[#222] rounded-lg overflow-y-auto px-2 py-2 shadow-inner">
                    {detections.length === 0 ? (
                        <div className="h-full flex flex-col items-center justify-center text-gray-700 opacity-50">
                            <Camera size={32} className="mb-2" />
                            <span className="text-xs font-mono">WAITING FOR TARGETS...</span>
                        </div>
                    ) : (
                        detections.map((d, i) => (
                            <div key={i} className="flex items-center justify-between p-3 mb-2 bg-[#1a1a1a] rounded border-l-2 border-red-500 animate-in slide-in-from-left-2">
                                <span className="text-white font-bold text-sm">{d.name || 'Unknown'}</span>
                                <span className="text-xs text-gray-500 font-mono">{d.time}</span>
                            </div>
                        ))
                    )}
                </div>
            </div>

            <canvas ref={canvasRef} className="hidden" />
        </div>
    );
}
