import { useState, useEffect } from 'react';
import axios from 'axios';
import { Settings, Play, Server, Radio, Monitor, Plus } from 'lucide-react';
import '../mobile.css';

interface FeedsProps {
    apiUrl: string;
}

const ServerFeeds: React.FC<FeedsProps> = ({ apiUrl }) => {
    const [configMode, setConfigMode] = useState(false);

    // Supporting 2 slots as requested
    const [cameras, setCameras] = useState([
        { id: 1, name: 'Main Gate', url: '', type: 'RTSP', active: false },
        { id: 2, name: 'Lobby Cam', url: '', type: 'RTSP', active: false }
    ]);
    const [selectedSlot, setSelectedSlot] = useState(0);

    // Mock Log
    const [log, setLog] = useState<any[]>([]);

    const updateCamera = (field: string, value: string) => {
        const newCams = [...cameras];
        newCams[selectedSlot] = { ...newCams[selectedSlot], [field]: value };
        setCameras(newCams);
    };

    const toggleConnect = async () => {
        const newCams = [...cameras];
        const cam = newCams[selectedSlot];

        if (cam.active) {
            cam.active = false;
            setLog(curr => [{ time: new Date().toLocaleTimeString(), event: `Disconnected: ${cam.name}`, type: 'info', cam: cam.name }, ...curr]);

            // Stop Server Processing
            try {
                await axios.post(`${apiUrl}/stop-stream`);
            } catch (e) { console.error(e); }

        } else {
            cam.active = true;
            setConfigMode(false);
            setLog(curr => [{ time: new Date().toLocaleTimeString(), event: `Stream Link: ${cam.name} -> Server`, type: 'success', cam: cam.name }, ...curr]);

            // Initiate Server Processing
            console.log(`Sending Stream URL ${cam.url} to ${apiUrl}/start-stream for processing`);
            try {
                await axios.post(`${apiUrl}/start-stream`, {
                    url: cam.url, // User enters TUNNEL URL here
                    name: cam.name
                });
            } catch (e) {
                console.error("Failed to start stream on server", e);
                setLog(curr => [{ time: new Date().toLocaleTimeString(), event: `Server Error: Could not start processing`, type: 'danger', cam: cam.name }, ...curr]);
            }
        }
        setCameras(newCams);
    };

    // POLL FOR ALERTS
    useEffect(() => {
        const interval = setInterval(async () => {
            // Only poll if a camera is active
            if (!cameras.some(c => c.active)) return;

            try {
                // In a real app: await axios.get(`${apiUrl}/alerts?since=${lastCheck}`)
                // Simulating a random backend alert for demonstration
                const chance = Math.random();
                if (chance > 0.8) {
                    const newAlert = {
                        time: new Date().toLocaleTimeString(),
                        event: chance > 0.9 ? 'SUSPECT DETECTED: UNKNOWN' : 'MOTION DETECTED',
                        type: chance > 0.9 ? 'danger' : 'warning',
                        cam: cameras.find(c => c.active)?.name || 'Unknown'
                    };
                    setLog(curr => [newAlert, ...curr.slice(0, 50)]);
                }
            } catch (e) {
                console.error("Alert poll failed", e);
            }
        }, 3000);

        return () => clearInterval(interval);
    }, [cameras, apiUrl]);

    return (
        <div className="app-container">
            {/* HEADER */}
            <div className="flex items-center justify-between mb-6">
                <h2 className="brand-title text-xl">Net Monitoring</h2>
                <button onClick={() => setConfigMode(!configMode)} className="text-gray-500 p-2 border border-gray-700 rounded">
                    <Settings size={24} />
                </button>
            </div>

            {/* SLOT SELECTOR */}
            <div className="flex gap-4 mb-6">
                {cameras.map((cam, i) => (
                    <button
                        key={cam.id}
                        onClick={() => setSelectedSlot(i)}
                        className={`flex-1 p-4 rounded-lg border flex flex-col items-center justify-center transition-all ${selectedSlot === i ? 'bg-[#111] border-gold slot-active' : 'bg-transparent border-gray-800'}`}
                    >
                        <Monitor size={24} className={cam.active ? 'text-green-500' : 'text-gray-600'} />
                        <span className="text-xs font-bold uppercase mt-2 text-white">{cam.name || `SLOT ${i + 1}`}</span>
                        <span className="text-[10px] text-gray-500">{cam.active ? 'LIVE' : 'OFFLINE'}</span>
                    </button>
                ))}
            </div>

            {/* CONFIG PANEL (active when mode is on OR slot is empty) */}
            {(configMode || !cameras[selectedSlot].url) ? (
                <div className="menu-card flex-col items-start mb-6 animate-in slide-in-from-top-5 text-left">
                    <h3 className="text-white font-bold text-lg mb-4 uppercase flex items-center gap-2">
                        <Radio size={20} className="text-gold" /> Config: Slot {selectedSlot + 1}
                    </h3>

                    <div className="input-group w-full">
                        <label className="input-label">Camera Name</label>
                        <input
                            value={cameras[selectedSlot].name}
                            onChange={e => updateCamera('name', e.target.value)}
                            className="auth-input"
                            placeholder="e.g. Main Gate"
                        />
                    </div>

                    <label className="input-label mb-2 block">Stream Type</label>
                    <div className="toggle-group">
                        {['RTSP', 'HTTP', 'WebRTC'].map(t => (
                            <button
                                key={t}
                                onClick={() => updateCamera('type', t)}
                                className={`toggle-btn ${cameras[selectedSlot].type === t ? 'active' : ''}`}
                            >
                                {t}
                            </button>
                        ))}
                    </div>

                    <div className="input-group w-full">
                        <label className="input-label">Endpoint URL</label>
                        <input
                            value={cameras[selectedSlot].url}
                            onChange={e => updateCamera('url', e.target.value)}
                            placeholder="rtsp://admin:pass@ip:554/stream"
                            className="auth-input font-mono"
                        />
                    </div>

                    <button onClick={toggleConnect} className="action-btn">
                        {cameras[selectedSlot].active ? 'Disconnect' : 'Connect Source'}
                    </button>
                </div>
            ) : (
                /* LIVE VIEW */
                <div className="animate-in fade-in">
                    {/* 5:4 VIDEO PLAYER */}
                    <div className="stream-container-5-4">
                        {cameras[selectedSlot].active ? (
                            <div className="text-center w-full h-full relative">
                                {/* Attempt to show IMG if HTTP, else Simulation */}
                                {cameras[selectedSlot].type === 'HTTP' ? (
                                    <img src={cameras[selectedSlot].url} className="stream-video" alt="stream" onError={(e) => e.currentTarget.style.display = 'none'} />
                                ) : (
                                    <div className="absolute inset-0 flex flex-col items-center justify-center bg-[#050505]">
                                        <Server size={48} className="text-green-500 mx-auto mb-4 animate-pulse" />
                                        <p className="text-sm text-green-500 font-mono font-bold">STREAMING TO SERVER</p>
                                        <p className="text-xs text-gray-500 mt-2">Processing backend analytics...</p>
                                    </div>
                                )}

                                <div className="absolute top-4 right-4 bg-red-600 text-white text-xs px-3 py-1 rounded font-bold animate-pulse">
                                    REC
                                </div>
                                <div className="absolute top-4 left-4 bg-black/50 text-gold text-xs px-3 py-1 rounded font-mono border border-gold/30">
                                    {cameras[selectedSlot].name}
                                </div>
                            </div>
                        ) : (
                            <div className="flex flex-col items-center justify-center h-full text-gray-700">
                                <Plus size={32} className="mb-2" />
                                <span className="text-sm font-bold">NO SIGNAL</span>
                            </div>
                        )}
                    </div>

                    {/* START DETECTION BUTTON */}
                    <button className="action-btn mb-6 flex items-center justify-center gap-3 bg-gold text-black w-full">
                        <Play size={20} fill="black" /> START DETECTION
                    </button>

                    {/* ALERT LIST */}
                    <div className="mt-4 text-left">
                        <h3 className="text-sm font-bold text-gray-700 uppercase mb-3 pl-2">Detection Events</h3>
                        <div className="bg-[#0a0a0a] border border-[#222] rounded-lg overflow-hidden max-h-60 overflow-y-auto">
                            {log.map((l, i) => (
                                <div key={i} className="alert-list-item animate-in slide-in-from-left-2">
                                    <div>
                                        <div className="text-white text-sm font-bold mb-1">{l.event}</div>
                                        <div className="flex items-center">
                                            <span className="timestamp">{l.time}</span>
                                            <span className="cam-badge">{l.cam}</span>
                                        </div>
                                    </div>
                                    {l.type === 'success' && <div className="w-2 h-2 rounded-full bg-green-500"></div>}
                                </div>
                            ))}
                            {log.length === 0 && <p className="text-gray-700 italic p-4 text-center text-sm">No recent alerts.</p>}
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

export default ServerFeeds;
