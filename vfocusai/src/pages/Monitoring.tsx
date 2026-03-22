import { useState, useEffect } from 'react';
import { Radio, Monitor, Activity, Settings, ChevronRight, ChevronLeft, VideoOff } from 'lucide-react';
import api from '../services/api';

const Monitoring = () => {
    const [cameras, setCameras] = useState<any[]>([]);
    const [activeCamIndex, setActiveCamIndex] = useState(0);
    const [streamActive, setStreamActive] = useState(false);
    const [stats, setStats] = useState<any>(null);
    const [loading, setLoading] = useState(true);

    const fetchCameras = async () => {
        try {
            const res = await api.get('/monitoring/cameras');
            setCameras(res.data.cameras || []);
        } catch (error) {
            console.error("Failed to fetch cameras", error);
        } finally {
            setLoading(false);
        }
    };

    const checkStatus = async (camId?: number) => {
        try {
            const res = await api.get('/monitoring/status', {
                params: { camera_id: camId }
            });
            setStreamActive(res.data.active);
            setStats(res.data);
        } catch (error) {
            console.error("Status check failed", error);
        }
    };

    useEffect(() => {
        fetchCameras();
        const interval = setInterval(() => {
            if (cameras.length > 0) {
                checkStatus(cameras[activeCamIndex]?.id);
            }
        }, 3000);
        return () => clearInterval(interval);
    }, [activeCamIndex, cameras.length]);

    const activeCamera = cameras[activeCamIndex];

    const nextCam = () => setActiveCamIndex((prev: number) => (prev + 1) % cameras.length);
    const prevCam = () => setActiveCamIndex((prev: number) => (prev - 1 + cameras.length) % cameras.length);

    const handleStart = async () => {
        if (!activeCamera) return;
        try {
            await api.post('/monitoring/start', {
                camera_id: activeCamera.id,
                camera_url: activeCamera.url
            });
            checkStatus(activeCamera.id);
        } catch (error) {
            alert("Initialization failed");
        }
    };

    const handleStop = async () => {
        if (!activeCamera) return;
        try {
            await api.post('/monitoring/stop', {
                camera_id: activeCamera.id
            });
            checkStatus(activeCamera.id);
        } catch (error) {
            console.error("Stop failed", error);
        }
    };

    if (loading) return <div className="flex h-[60vh] items-center justify-center font-bold text-gray-500 animate-pulse uppercase tracking-widest">Scanning Network...</div>;

    return (
        <div className="space-y-6">
            <header className="flex items-center justify-between mb-2">
                <div>
                    <h2 className="text-2xl font-display font-black tracking-tighter uppercase italic">Forensics</h2>
                    <p className="text-[10px] font-bold text-gray-500 tracking-widest uppercase">Node: {activeCamera?.name || 'GENERIC'}</p>
                </div>
                {streamActive ? (
                    <div className="flex items-center px-3 py-1 bg-red-500/10 border border-red-500/20 rounded-full text-red-500 text-[10px] font-black animate-pulse">
                        <Radio size={12} className="mr-1.5" /> LIVE
                    </div>
                ) : (
                    <div className="flex items-center px-3 py-1 bg-white/5 border border-white/10 rounded-full text-gray-500 text-[10px] font-black italic">
                        IDLE
                    </div>
                )}
            </header>

            {/* Video Feed */}
            <div className="relative aspect-video bg-black rounded-[2rem] overflow-hidden border border-white/10 shadow-2xl group active:scale-[0.98] transition-transform">
                {streamActive ? (
                    <img
                        src={`/api/monitoring/video_feed/${activeCamera?.id}`}
                        alt="Stream"
                        className="w-full h-full object-cover"
                    />
                ) : (
                    <div className="absolute inset-0 flex flex-col items-center justify-center text-gray-700 bg-[radial-gradient(circle_at_center,_#111_0%,_#000_100%)]">
                        <VideoOff size={48} className="mb-4 opacity-20" />
                        <span className="text-[10px] font-bold tracking-widest uppercase opacity-40">Feed Connection Restricted</span>
                    </div>
                )}

                {/* HUD Overlay */}
                <div className="absolute inset-0 pointer-events-none flex flex-col justify-between p-4">
                    <div className="flex justify-between items-start opacity-60">
                        <div className="text-[8px] font-mono text-gold-500 uppercase tracking-widest">
                            {new Date().toISOString().split('T')[1].substring(0, 8)}
                        </div>
                        <div className="text-[8px] font-mono text-gray-500 uppercase">
                            vF.SYS.v1.0
                        </div>
                    </div>

                    {streamActive && (
                        <div className="flex justify-between items-end">
                            <div className="flex space-x-2">
                                <div className="px-2 py-0.5 bg-black/50 backdrop-blur-sm rounded-md border border-white/10 flex flex-col items-center">
                                    <span className="text-[6px] text-gray-500 font-bold uppercase">Net</span>
                                    <span className="text-[10px] font-mono font-bold text-green-500">{(stats?.fps || 0).toFixed(0)}</span>
                                </div>
                                <div className="px-2 py-0.5 bg-black/50 backdrop-blur-sm rounded-md border border-white/10 flex flex-col items-center">
                                    <span className="text-[6px] text-gray-500 font-bold uppercase">A.I.</span>
                                    <span className="text-[10px] font-mono font-bold text-gold-500">{(stats?.ai_fps || 0).toFixed(0)}</span>
                                </div>
                            </div>
                            <div className="text-[10px] font-black text-white italic tracking-tighter">
                                SECTOR {activeCamIndex + 1}
                            </div>
                        </div>
                    )}
                </div>
            </div>

            {/* Controls */}
            <div className="grid grid-cols-2 gap-4">
                {!streamActive ? (
                    <button onClick={handleStart} className="btn-primary flex items-center justify-center">
                        <Monitor className="mr-2" size={20} /> INITIALIZE
                    </button>
                ) : (
                    <button onClick={handleStop} className="w-full bg-red-600/20 border border-red-500/20 text-red-500 font-bold py-4 rounded-2xl active:scale-95 transition-all">
                        TERMINATE
                    </button>
                )}
                <div className="flex gap-2">
                    <button onClick={prevCam} className="flex-1 glass rounded-2xl flex items-center justify-center text-white active:bg-white/10 transition-colors">
                        <ChevronLeft size={24} />
                    </button>
                    <button onClick={nextCam} className="flex-1 glass rounded-2xl flex items-center justify-center text-white active:bg-white/10 transition-colors">
                        <ChevronRight size={24} />
                    </button>
                </div>
            </div>

            {/* Quick Stats */}
            <div className="grid grid-cols-3 gap-3">
                <div className="card p-4 flex flex-col items-center justify-center text-center">
                    <Activity size={16} className="text-gold-500 mb-1" />
                    <span className="text-[8px] font-black text-gray-500 uppercase">Detection</span>
                    <span className="text-xs font-bold text-white mt-1">Active</span>
                </div>
                <div className="card p-4 flex flex-col items-center justify-center text-center">
                    <Settings size={16} className="text-gold-500 mb-1" />
                    <span className="text-[8px] font-black text-gray-500 uppercase">Accuracy</span>
                    <span className="text-xs font-bold text-white mt-1">94%</span>
                </div>
                <div className="card p-4 flex flex-col items-center justify-center text-center">
                    <Monitor size={16} className="text-gold-500 mb-1" />
                    <span className="text-[8px] font-black text-gray-500 uppercase">Buffer</span>
                    <span className="text-xs font-bold text-white mt-1">0.1s</span>
                </div>
            </div>
        </div>
    );
};

export default Monitoring;
