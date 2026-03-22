import React, { useState, useEffect, useRef } from 'react';
import {
    Radio,
    Settings,
    X,
    ShieldAlert,
    Plus,
    Monitor,
    Activity,
    Trash2,
    RefreshCw,
    Video,
    CheckCircle2
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import api from '../services/api';

const LiveMonitor = () => {
    const [streamActive, setStreamActive] = useState(false);
    const [alerts, setAlerts] = useState<any[]>([]);
    const [stats, setStats] = useState<any>(null);
    const [latestAlert, setLatestAlert] = useState<any>(null);
    const [showPopup, setShowPopup] = useState(false);
    const [showSetupModal, setShowSetupModal] = useState(false);
    const [activeCamIndex, setActiveCamIndex] = useState(0);
    const [cameras, setCameras] = useState<any[]>([]);
    const [agents, setAgents] = useState<any[]>([]);

    // Setup Form State
    const [setupForm, setSetupForm] = useState({
        id: null as number | null,
        url: '',
        name: '',
        type: 'ip_camera'
    });

    const lastAlertId = useRef<string | null>(null);
    const relayVideoRef = useRef<HTMLVideoElement>(null);
    const relayCanvasRef = useRef<HTMLCanvasElement>(null);
    const relayIntervalRef = useRef<any>(null);
    const [relayProcessedImage, setRelayProcessedImage] = useState<string | null>(null);

    // Auto-fill URL for webcam types
    useEffect(() => {
        if (setupForm.type === 'webcam') {
            setSetupForm(prev => ({ ...prev, url: '0' }));
        } else if (setupForm.type === 'webcam_relay') {
            setSetupForm(prev => ({ ...prev, url: 'client-relay' }));
        }
    }, [setupForm.type]);


    const fetchCameras = async () => {
        try {
            const res = await api.get('/monitoring/cameras');
            setCameras(res.data.cameras || []);
        } catch (error) {
            console.error("Failed to fetch cameras", error);
        }
    };

    const fetchAgents = async () => {
        try {
            const res = await api.get('/monitoring/agents');
            setAgents(res.data.agents || []);
        } catch (error) {
            console.error("Failed to fetch agents", error);
        }
    };

    const checkStatus = async () => {
        try {
            const res = await api.get('/monitoring/status', {
                params: { camera_id: activeCamera?.id }
            });
            setStreamActive(res.data.active);
            setStats(res.data);
        } catch (error) {
            console.error("Status check failed", error);
        }
    };

    const fetchAlerts = async () => {
        try {
            const res = await api.get('/dashboard/stats');
            if (res.data.recent_alerts && res.data.recent_alerts.length > 0) {
                const newAlerts = res.data.recent_alerts;
                setAlerts(newAlerts);

                const mostRecent = newAlerts[0];
                const alertKey = `${mostRecent.suspect}-${mostRecent.timestamp}`;

                if (lastAlertId.current !== alertKey) {
                    setLatestAlert(mostRecent);
                    setShowPopup(true);
                    lastAlertId.current = alertKey;

                    // Send Desktop Notification
                    if ("Notification" in window && Notification.permission === "granted") {
                        try {
                            new Notification(`Security Alert: ${mostRecent.suspect}`, {
                                body: `Detected in ${mostRecent.camera || 'Main Sector'} (${(mostRecent.confidence * 100).toFixed(0)}% Match)`,
                                icon: mostRecent.image_url ? mostRecent.image_url : undefined,
                                silent: false
                            });
                        } catch (e) {
                            console.error("Notification failed", e);
                        }
                    }

                    setTimeout(() => setShowPopup(false), 5000);
                }
            }
        } catch (error) {
            console.error("Alerts fetch failed", error);
        }
    };

    useEffect(() => {
        const init = async () => {
            await fetchCameras();
            await fetchAgents();
            await checkStatus();
            await fetchAlerts();

            // Request Notification Permission
            if ("Notification" in window && Notification.permission !== "granted") {
                await Notification.requestPermission();
            }
        };
        init();

        const interval = setInterval(() => {
            checkStatus();
            fetchAlerts();
            fetchAgents();
        }, 3000);

        return () => clearInterval(interval);
    }, []);

    const handleStartMonitoring = async (cameraUrl: string) => {
        try {
            await api.post('/monitoring/start', {
                camera_id: activeCamera?.id,
                camera_url: cameraUrl
            });
            checkStatus();
        } catch (error: any) {
            alert(error.response?.data?.message || "Failed to start monitoring");
        }
    };

    const handleStopMonitoring = async () => {
        // Stop server-side monitoring
        try {
            await api.post('/monitoring/stop', {
                camera_id: activeCamera?.id
            });
            checkStatus();
        } catch (error) {
            console.error("Stop failed", error);
        }

        // Stop client-side relay
        if (relayIntervalRef.current) {
            clearInterval(relayIntervalRef.current);
            relayIntervalRef.current = null;
        }

        if (relayVideoRef.current && relayVideoRef.current.srcObject) {
            const stream = relayVideoRef.current.srcObject as MediaStream;
            stream.getTracks().forEach(track => track.stop());
            relayVideoRef.current.srcObject = null;
        }

        setStreamActive(false);
        setRelayProcessedImage(null);
    };

    const startRelayMonitoring = async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ video: true });
            if (relayVideoRef.current) {
                relayVideoRef.current.srcObject = stream;
                // Wait for video to be ready
                relayVideoRef.current.onloadedmetadata = () => {
                    relayVideoRef.current?.play();
                    setStreamActive(true);

                    // Start processing loop
                    relayIntervalRef.current = setInterval(async () => {
                        if (!relayVideoRef.current || !relayCanvasRef.current) return;

                        const video = relayVideoRef.current;
                        const canvas = relayCanvasRef.current;
                        const context = canvas.getContext('2d');

                        if (!context) return;

                        canvas.width = video.videoWidth;
                        canvas.height = video.videoHeight;
                        context.drawImage(video, 0, 0, canvas.width, canvas.height);

                        canvas.toBlob(async (blob) => {
                            if (!blob) return;

                            const formData = new FormData();
                            formData.append('frame', blob, 'frame.jpg');

                            try {
                                const res = await api.post('/analyze-frame', formData, {
                                    headers: { 'Content-Type': 'multipart/form-data' }
                                });

                                if (res.data.success) {
                                    setRelayProcessedImage(res.data.processed_image);

                                    // Handle alerts locally if needed, or rely on global poller?
                                    // Global poller fetches from server state. The analyze endpoint 
                                    // should update the global matcher state on server, so poll should pick it up.
                                    // But let's verify alerts immediately
                                    if (res.data.alerts && res.data.alerts.length > 0) {
                                        // Update recent alert just for visual feedback if needed
                                    }
                                }
                            } catch (e) {
                                console.error("Frame analysis failed", e);
                            }
                        }, 'image/jpeg', 0.8);

                    }, 200); // 5 FPS
                };
            }
        } catch (err) {
            console.error("Webcam access denied", err);
            alert("Could not access webcam. Please allow permissions.");
        }
    };

    const handleClearAlerts = async () => {
        try {
            await api.post('/monitoring/clear-alerts');
            setAlerts([]);
        } catch (error) {
            console.error("Failed to clear alerts", error);
        }
    };

    const handleSaveSetup = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            await api.post('/monitoring/save-config', {
                camera_url: setupForm.url,
                name: setupForm.name,
                source_type: setupForm.type,
                id: setupForm.id // Use ID from form
            });
            setShowSetupModal(false);
            fetchCameras();
        } catch (error) {
            alert("Failed to save camera");
        }
    };

    const openSetupModal = () => {
        if (activeCamera) {
            setSetupForm({
                id: activeCamera.id,
                url: activeCamera.url,
                name: activeCamera.name,
                type: activeCamera.type || 'ip_camera'
            });
        } else {
            setSetupForm({
                id: null,
                url: '',
                name: `Camera ${activeCamIndex + 1}`,
                type: 'ip_camera'
            });
        }
        setShowSetupModal(true);
    };

    const handleCamSwitch = (index: number) => {
        setActiveCamIndex(index);
        // Instant check when switching
        setTimeout(() => checkStatus(), 100);
    };

    // Merge database cameras and live agents
    const allSources = [
        ...cameras,
        ...agents.map(a => ({
            id: null,
            client_id: a.client_id,
            name: a.camera_name,
            type: 'agent',
            status: 'Online',
            url: null
        }))
    ];
    const activeCamera = allSources.length > 0 ? allSources[activeCamIndex] : null;

    return (
        <div className="space-y-6 relative h-full">
            {/* Alert Popup */}
            <AnimatePresence>
                {showPopup && latestAlert && (
                    <motion.div
                        initial={{ opacity: 0, x: 100 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, scale: 0.9 }}
                        className={`fixed top-24 right-8 z-[100] w-80 backdrop-blur-md text-white p-5 rounded-3xl shadow-2xl border ${latestAlert.category === 'vip'
                            ? 'bg-green-600/90 border-green-400/50'
                            : 'bg-red-600/90 border-red-400/50'
                            }`}
                    >
                        <div className="flex items-start justify-between">
                            <div className="flex items-center space-x-4">
                                <div className={`w-16 h-16 rounded-full overflow-hidden border-2 border-white/20 shadow-lg ${latestAlert.category === 'vip' ? 'ring-2 ring-green-500/50' : 'ring-2 ring-red-500/50'
                                    }`}>
                                    {latestAlert.image_url ? (
                                        <img src={latestAlert.image_url} alt={latestAlert.suspect} className="w-full h-full object-cover" />
                                    ) : (
                                        <div className={`w-full h-full flex items-center justify-center ${latestAlert.category === 'vip' ? 'bg-green-600' : 'bg-red-600'}`}>
                                            <span className="text-xl font-bold">{latestAlert.suspect.charAt(0)}</span>
                                        </div>
                                    )}
                                </div>
                                <div>
                                    <h4 className="font-bold text-lg leading-tight">
                                        {latestAlert.category === 'vip' ? 'VIP Identified' : 'Face Detected!'}
                                    </h4>
                                    <p className="text-sm opacity-90 font-medium">{latestAlert.suspect}</p>
                                </div>
                            </div>
                            <button onClick={() => setShowPopup(false)} className="p-1 hover:bg-white/10 rounded-full transition-colors">
                                <X size={18} />
                            </button>
                        </div>
                        <div className="mt-4 pt-3 border-t border-white/10 flex justify-between items-center text-[10px] font-bold tracking-widest uppercase">
                            <span>Sector: {latestAlert.camera || 'Main'}</span>
                            <span className="text-white/60">Match: {(latestAlert.confidence * 100).toFixed(1)}%</span>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* Setup Modal */}
            <AnimatePresence>
                {showSetupModal && (
                    <div className="fixed inset-0 z-[110] flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
                        <motion.div
                            initial={{ scale: 0.9, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            className="bg-obsidian-900 border border-white/10 p-8 rounded-3xl w-full max-w-md shadow-2xl"
                        >
                            <div className="flex justify-between items-center mb-6">
                                <h3 className="text-2xl font-bold text-white flex items-center">
                                    <Settings className="mr-3 text-gold-500" />
                                    Setup Camera {activeCamIndex + 1}
                                </h3>
                                <button onClick={() => setShowSetupModal(false)} className="text-gray-400 hover:text-white">
                                    <X size={24} />
                                </button>
                            </div>

                            <form onSubmit={handleSaveSetup} className="space-y-4">
                                <div>
                                    <label className="block text-sm text-gray-400 mb-1">Camera Name</label>
                                    <input
                                        type="text"
                                        className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white focus:border-gold-500 outline-none"
                                        placeholder="e.g. Main Entrance"
                                        value={setupForm.name}
                                        onChange={e => setSetupForm({ ...setupForm, name: e.target.value })}
                                        required
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-1">URL / RTSP / HTTP Link</label>
                                    {setupForm.type === 'webcam' || setupForm.type === 'webcam_relay' ? (
                                        <div className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-gray-500 italic">
                                            {setupForm.type === 'webcam' ? 'Using Local Server Device (Index 0)' : 'Using Browser Camera'}
                                        </div>
                                    ) : (
                                        <input
                                            type="text"
                                            className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white focus:border-gold-500 outline-none"
                                            placeholder="rtsp://... or http://..."
                                            value={setupForm.url}
                                            onChange={e => setSetupForm({ ...setupForm, url: e.target.value })}
                                            required
                                        />
                                    )}
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-1">Source Type</label>
                                    <select
                                        className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white focus:border-gold-500 outline-none"
                                        value={setupForm.type}
                                        onChange={e => setSetupForm({ ...setupForm, type: e.target.value })}
                                    >
                                        <option value="ip_camera" className="bg-obsidian-900 text-white">IP Camera / CCTV</option>
                                        <option value="rtsp" className="bg-obsidian-900 text-white">RTSP Stream</option>
                                        <option value="webcam" className="bg-obsidian-900 text-white">Localized Webcam (Server side)</option>
                                        <option value="webcam_relay" className="bg-obsidian-900 text-white">Browser Cam Relay (Client side)</option>
                                    </select>
                                </div>
                                <button type="submit" className="w-full bg-gold-600 hover:bg-gold-500 text-black font-bold py-3 rounded-xl transition-colors mt-4">
                                    Apply Configuration
                                </button>
                            </form>
                        </motion.div>
                    </div>
                )}
            </AnimatePresence>

            {/* Main Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h2 className="text-3xl font-display font-bold text-white uppercase tracking-tighter">Live Forensics</h2>
                    <p className="text-gray-400 text-sm">Autonomous Visual Surveillance System</p>
                </div>
                <div className="flex items-center space-x-4">
                    {streamActive ? (
                        <div className="flex items-center px-4 py-2 rounded-xl bg-red-500/10 border border-red-500/20 text-red-500 text-sm font-bold animate-pulse">
                            <Radio size={16} className="mr-2" />
                            SURVEILLANCE ACTIVE
                        </div>
                    ) : (
                        <div className="flex items-center px-4 py-2 rounded-xl bg-white/5 border border-white/10 text-gray-400 text-sm font-bold">
                            <Video size={16} className="mr-2" />
                            IDLE MODE
                        </div>
                    )}
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 h-[calc(100vh-220px)] overflow-hidden">
                {/* Sidebar: LEFT Alerts & Activity */}
                <div className="lg:col-span-1 bg-obsidian-900/50 border border-white/5 rounded-3xl p-5 flex flex-col backdrop-blur-md relative overflow-hidden h-full">
                    <div className="mb-6 flex items-center justify-between">
                        <h3 className="text-lg font-bold text-white flex items-center">
                            <ShieldAlert className="text-red-500 mr-2" size={20} />
                            Alert Stream
                        </h3>
                        <div className="relative group/settings">
                            <button className="p-2 hover:bg-white/5 rounded-lg text-gray-400 transition-colors">
                                <Settings size={18} />
                            </button>
                            <div className="absolute right-0 top-full mt-2 w-48 bg-obsidian-800 border border-white/10 rounded-xl shadow-2xl opacity-0 invisible group-hover/settings:opacity-100 group-hover/settings:visible transition-all z-[120] overflow-hidden">
                                <button className="w-full text-left px-4 py-3 text-sm text-gray-300 hover:bg-white/5 hover:text-gold-500 flex items-center">
                                    <Activity size={14} className="mr-2" />
                                    Sensitivity High
                                </button>
                                <button className="w-full text-left px-4 py-3 text-sm text-gray-300 hover:bg-white/5 hover:text-gold-500 flex items-center">
                                    <RefreshCw size={14} className="mr-2" />
                                    Restart AI Engine
                                </button>
                                <div className="border-t border-white/5 my-1"></div>
                                <button
                                    onClick={handleClearAlerts}
                                    className="w-full text-left px-4 py-3 text-sm text-red-400 hover:bg-red-500/10 flex items-center"
                                >
                                    <Trash2 size={14} className="mr-2" />
                                    Clear History
                                </button>
                            </div>
                        </div>
                    </div>

                    <div className="flex-1 overflow-y-auto space-y-4 custom-scrollbar pr-2 min-h-0">
                        {alerts.length === 0 ? (
                            <div className="flex flex-col items-center justify-center h-full text-gray-600 text-center px-4">
                                <Activity size={32} className="mb-4 opacity-20" />
                                <p className="text-sm">Waiting for triggers...</p>
                            </div>
                        ) : (
                            alerts.map((alert, idx) => (
                                <motion.div
                                    initial={{ opacity: 0, x: -20 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    key={idx}
                                    className={`p-4 border rounded-2xl transition-all cursor-pointer group ${alert.category === 'vip'
                                        ? 'bg-green-500/5 border-green-500/10 hover:bg-green-500/10 hover:border-green-500/30'
                                        : 'bg-white/[0.02] border-white/5 hover:bg-red-900/10 hover:border-red-500/30'
                                        }`}
                                >
                                    <div className="flex items-start space-x-3">
                                        <div className={`w-12 h-12 rounded-full overflow-hidden flex-shrink-0 border border-white/10 shadow-lg group-hover:scale-105 transition-transform`}>
                                            {alert.image_url ? (
                                                <img src={alert.image_url} alt={alert.suspect} className="w-full h-full object-cover" />
                                            ) : (
                                                <div className={`w-full h-full flex items-center justify-center text-white font-bold text-lg ${alert.category === 'vip' ? 'bg-gradient-to-br from-green-500 to-green-800' : 'bg-gradient-to-br from-red-600 to-red-900'}`}>
                                                    {alert.suspect.substring(0, 1)}
                                                </div>
                                            )}
                                        </div>
                                        <div className="flex-1 min-w-0">
                                            <div className="flex justify-between items-start">
                                                <p className={`text-sm font-black truncate uppercase tracking-wider ${alert.category === 'vip' ? 'text-green-500' : 'text-red-500'
                                                    }`}>
                                                    {alert.suspect}
                                                </p>
                                                <span className="text-[10px] font-mono text-gray-500">{alert.timestamp.split(' ')[1]}</span>
                                            </div>
                                            <p className="text-[11px] text-gray-400 mt-1 flex items-center capitalize">
                                                <span className={`w-1.5 h-1.5 rounded-full mr-2 ${alert.category === 'vip' ? 'bg-green-500' : 'bg-red-500'}`}></span>
                                                {alert.category === 'vip' ? 'VIP Entry' : 'Level 2 Warning'}
                                            </p>
                                            <div className="mt-2 h-1 bg-white/5 rounded-full overflow-hidden">
                                                <div className={`h-full ${alert.category === 'vip' ? 'bg-green-500' : 'bg-gold-500'}`} style={{ width: `${(alert.confidence || 0.8) * 100}%` }}></div>
                                            </div>
                                        </div>
                                    </div>
                                </motion.div>
                            ))
                        )}
                    </div>

                    <button
                        onClick={handleClearAlerts}
                        className="mt-4 w-full py-3 bg-white/5 hover:bg-white/10 border border-white/10 rounded-xl text-gray-400 text-xs font-bold transition-all uppercase tracking-widest flex items-center justify-center"
                    >
                        Clear Log
                    </button>
                </div>

                {/* Main Content: RIGHT Video Grid */}
                <div className="lg:col-span-3 flex flex-col space-y-6 h-full min-h-0">
                    {/* Primary Feed Container */}
                    <div className="relative flex-1 min-h-0 bg-black rounded-[2rem] overflow-hidden border border-white/10 shadow-[0_0_50px_rgba(0,0,0,0.5)] group">
                        {streamActive && activeCamera?.type === 'webcam_relay' ? (
                            <div className="relative w-full h-full flex items-center justify-center">
                                {/* Hidden source video */}
                                <video
                                    ref={relayVideoRef}
                                    className="hidden"
                                    muted
                                    playsInline
                                />
                                <canvas ref={relayCanvasRef} className="hidden" />

                                {/* Display processed result from server or raw video if processing lag */}
                                {relayProcessedImage ? (
                                    <img
                                        src={relayProcessedImage}
                                        alt="AI Processed Feed"
                                        className="max-w-full max-h-full object-contain"
                                    />
                                ) : (
                                    <div className="flex items-center justify-center h-full text-gold-500 animate-pulse">
                                        INITIALIZING AGENTIC RELAY...
                                    </div>
                                )}
                            </div>
                        ) : (
                            // Show agent stream or database camera stream
                            activeCamera && (activeCamera.client_id || (streamActive && stats?.active_camera_id === activeCamera?.id)) ? (
                                <img
                                    src={activeCamera.client_id
                                        ? `/api/monitoring/video_feed/${activeCamera.client_id}`
                                        : `/api/monitoring/video_feed/${activeCamera.id}`}
                                    alt="Live Operational Stream"
                                    className="max-w-full max-h-full object-contain mx-auto"
                                />
                            ) : (
                                <div className="absolute inset-0 flex flex-col items-center justify-center text-gray-500 space-y-6 bg-[radial-gradient(circle_at_center,_var(--tw-gradient-stops))] from-obsidian-900 to-black">
                                    <div className="p-8 rounded-full bg-white/5 border border-white/10 relative overflow-hidden">
                                        <Monitor size={64} className="opacity-20 animate-pulse" />
                                        <div className="absolute inset-0 bg-gold-500/5 blur-3xl"></div>
                                    </div>
                                    <div className="text-center">
                                        <h4 className="text-xl font-bold text-white mb-2">
                                            {activeCamera ? activeCamera.name : `CAM-0${activeCamIndex + 1} NOT CONFIGURED`}
                                        </h4>
                                        <div className="flex items-center justify-center space-x-3">
                                            <button
                                                onClick={openSetupModal}
                                                className="px-6 py-2 bg-gold-600 hover:bg-gold-500 text-black text-sm font-bold rounded-full transition-all flex items-center"
                                            >
                                                <Plus size={16} className="mr-2" />
                                                Setup Component
                                            </button>
                                            {activeCamera && (
                                                <button
                                                    onClick={() => activeCamera.type === 'webcam_relay' ? startRelayMonitoring() : handleStartMonitoring(activeCamera.url)}
                                                    className="px-6 py-2 border border-white/10 hover:bg-white/5 text-white text-sm font-bold rounded-full transition-all"
                                                >
                                                    Initialize Feed
                                                </button>
                                            )}
                                        </div>
                                    </div>
                                </div>
                            )
                        )}

                        {/* Overlay: HUD Elements */}
                        {streamActive && stats?.active_camera_id === activeCamera?.id && (
                            <>
                                <div className="absolute top-6 left-6 flex space-x-3">
                                    <div className="px-3 py-1 bg-black/80 backdrop-blur-md border border-white/10 rounded-lg flex items-center space-x-2">
                                        <div className="w-2 h-2 rounded-full bg-red-500 animate-ping"></div>
                                        <span className="text-xs font-mono text-white tracking-widest">{activeCamera?.name.toUpperCase() || 'PRIMARY-SEC-01'}</span>
                                    </div>
                                    <div className="px-3 py-1 bg-gold-600 text-black text-[10px] font-black rounded-lg flex items-center">
                                        AGENTIC AI CORE - ACTIVE
                                    </div>
                                </div>
                                <div className="absolute bottom-6 left-6 flex space-x-3">
                                    <button
                                        onClick={handleStopMonitoring}
                                        className="px-4 py-2 bg-red-600 hover:bg-red-500 text-white text-xs font-bold rounded-xl transition-all flex items-center"
                                    >
                                        TERMINATE SESSION
                                    </button>
                                </div>
                                <div className="absolute top-6 right-6 flex flex-col items-end space-y-2">
                                    <div className="flex space-x-2">
                                        <div className="px-3 py-1 bg-black/60 backdrop-blur-xl border border-white/10 rounded-lg flex flex-col items-end">
                                            <span className="text-[8px] text-gray-400 font-bold uppercase tracking-tighter">Resolution</span>
                                            <span className="text-xs font-mono text-white font-bold">{stats?.resolution || 'N/A'}</span>
                                        </div>
                                        <div className="px-3 py-1 bg-black/60 backdrop-blur-xl border border-white/10 rounded-lg flex flex-col items-end">
                                            <span className="text-[8px] text-gray-400 font-bold uppercase tracking-tighter">Network FPS</span>
                                            <span className="text-xs font-mono text-green-400 font-bold">{(stats?.fps || 0).toFixed(1)}</span>
                                        </div>
                                        <div className="px-3 py-1 bg-black/60 backdrop-blur-xl border border-white/10 rounded-lg flex flex-col items-end">
                                            <span className="text-[8px] text-gray-400 font-bold uppercase tracking-tighter">Neural FPS</span>
                                            <span className="text-xs font-mono text-gold-500 font-bold">{(stats?.ai_fps || 0).toFixed(1)}</span>
                                        </div>
                                    </div>
                                    <div className="flex items-center space-x-2 px-3 py-1 bg-green-500/10 border border-green-500/20 rounded-full">
                                        <Activity className="text-green-500 animate-pulse" size={12} />
                                        <span className="text-[9px] text-green-500 font-black uppercase">Engine Stable</span>
                                    </div>
                                </div>
                            </>
                        )}
                    </div>

                    {/* Camera Thumbnails / Selection */}
                    <div className="grid grid-cols-4 gap-4">
                        {/* Show up to 4 sources (cameras + agents) */}
                        {[0, 1, 2, 3].map((idx) => {
                            const source = allSources[idx];
                            const isActive = activeCamIndex === idx;
                            const isLive = source?.client_id || (streamActive && stats?.camera_url === source?.url);

                            return (
                                <motion.div
                                    whileHover={{ scale: 1.02 }}
                                    onClick={() => handleCamSwitch(idx)}
                                    key={idx}
                                    className={`relative aspect-video rounded-2xl cursor-pointer overflow-hidden border-2 transition-all group ${isActive ? 'border-gold-500 ring-4 ring-gold-500/20' : 'border-white/5 hover:border-white/20'
                                        } ${source ? 'bg-black' : 'bg-obsidian-900 border-dashed'}`}
                                >
                                    {source ? (
                                        <div className="absolute inset-0 flex items-center justify-center">
                                            <Video className={`text-white transition-opacity ${isActive ? 'opacity-100' : 'opacity-20'}`} />
                                            <div className="absolute bottom-0 inset-x-0 p-2 bg-gradient-to-t from-black to-transparent">
                                                <p className="text-[10px] font-bold text-white truncate">{source.name}</p>
                                                {source.client_id && (
                                                    <p className="text-[8px] text-gold-400 font-mono">AGENT</p>
                                                )}
                                            </div>
                                            {isLive && (
                                                <div className="absolute top-2 right-2 flex space-x-1">
                                                    <div className="w-1.5 h-1.5 rounded-full bg-red-500"></div>
                                                </div>
                                            )}
                                        </div>
                                    ) : (
                                        <div className="absolute inset-0 flex flex-col items-center justify-center text-gray-600">
                                            <Plus size={16} />
                                            <span className="text-[8px] mt-1 font-bold uppercase">Empty Slot</span>
                                        </div>
                                    )}
                                    {isActive && (
                                        <div className="absolute top-0 right-0 p-1 bg-gold-500 text-black">
                                            <CheckCircle2 size={12} />
                                        </div>
                                    )}
                                </motion.div>
                            );
                        })}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default LiveMonitor;
