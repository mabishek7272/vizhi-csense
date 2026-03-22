import React, { useState, useRef, useEffect } from 'react';
import { Upload, Play, FileVideo, ShieldAlert, Clock, Search, CheckCircle, Database, ChevronRight, Download, Camera } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import api from '../services/api';

interface ForensicMatch {
    id: number;
    suspect: string;
    confidence: number;
    time: number;
    screenshot: string;
}

const ForensicLab = () => {
    const [file, setFile] = useState<File | null>(null);
    const [jobId, setJobId] = useState<number | null>(null);
    const [status, setStatus] = useState<string>('idle'); // idle, uploading, processing, completed
    const [progress, setProgress] = useState(0);
    const [results, setResults] = useState<ForensicMatch[]>([]);
    const videoRef = useRef<HTMLVideoElement>(null);
    const [activeMatch, setActiveMatch] = useState<ForensicMatch | null>(null);

    // Poll for status
    useEffect(() => {
        let timer: any;
        if (status === 'processing' && jobId) {
            timer = setInterval(async () => {
                try {
                    const res = await api.get(`/forensics/status/${jobId}`);
                    setProgress(res.data.progress);
                    if (res.data.status === 'completed') {
                        setStatus('completed');
                        fetchResults(jobId);
                    }
                } catch (e) {
                    console.error("Status check failed", e);
                }
            }, 2000);
        }
        return () => clearInterval(timer);
    }, [status, jobId]);

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files[0]) {
            setFile(e.target.files[0]);
            setStatus('idle');
            setResults([]);
            setJobId(null);
        }
    };

    const handleStartAnalysis = async () => {
        if (!file) return;

        setStatus('uploading');
        const formData = new FormData();
        formData.append('file', file);

        try {
            const uploadRes = await api.post('/forensics/upload', formData);
            const newJobId = uploadRes.data.job_id;
            setJobId(newJobId);

            await api.post(`/forensics/start-scan/${newJobId}`);
            setStatus('processing');
        } catch (error) {
            console.error("Upload failed", error);
            setStatus('idle');
        }
    };

    const fetchResults = async (id: number) => {
        try {
            const res = await api.get(`/forensics/results/${id}`);
            setResults(res.data.matches);
        } catch (e) {
            console.error("Failed to fetch results", e);
        }
    };

    const jumpToTime = (match: ForensicMatch) => {
        setActiveMatch(match);
        if (videoRef.current) {
            videoRef.current.currentTime = match.time;
            videoRef.current.play();
        }
    };

    const formatTime = (seconds: number) => {
        const mins = Math.floor(seconds / 60);
        const secs = Math.floor(seconds % 60);
        return `${mins}:${secs.toString().padStart(2, '0')}`;
    };

    const handleExport = async () => {
        if (!jobId) return;
        try {
            const res = await api.get(`/forensics/export/${jobId}`, { responseType: 'blob' });
            // Create blob link to download
            const url = window.URL.createObjectURL(new Blob([res.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `Forensic_Report_${jobId}.pdf`);
            document.body.appendChild(link);
            link.click();
            link.parentNode?.removeChild(link);
        } catch (e) {
            console.error("Export failed", e);
        }
    };

    return (
        <div className="space-y-6 h-[calc(100vh-120px)] flex flex-col overflow-hidden">
            {/* Header: Pro Lab Aesthetic */}
            <div className="flex items-center justify-between bg-obsidian-900 pb-4 border-b border-white/5">
                <div>
                    <h1 className="text-4xl font-display font-black text-white uppercase tracking-tighter flex items-center">
                        <Search className="mr-3 text-gold-500" size={32} />
                        Forensic Lab <span className="text-gold-500 ml-2 text-lg">v3.0 Analysis</span>
                    </h1>
                    <p className="text-gray-500 text-xs font-mono uppercase tracking-[0.2em]">Neural Evidence Extraction & Identification Suite</p>
                </div>

                <div className="flex items-center space-x-4">
                    {status === 'processing' && (
                        <div className="flex flex-col items-end">
                            <span className="text-[10px] font-black text-gold-500 mb-1 animate-pulse">SCANNING FOOTAGE: {progress}%</span>
                            <div className="w-48 h-1 bg-white/5 rounded-full overflow-hidden">
                                <motion.div
                                    className="h-full bg-gold-500"
                                    initial={{ width: 0 }}
                                    animate={{ width: `${progress}%` }}
                                />
                            </div>
                        </div>
                    )}
                    <div className="px-4 py-2 bg-white/5 rounded-xl border border-white/10 flex items-center space-x-3">
                        <Database size={16} className="text-gold-500" />
                        <span className="text-sm font-bold text-white uppercase tracking-widest">{results.length} EVIDENCE MATCHES</span>
                    </div>
                </div>
            </div>

            <div className="flex-1 grid grid-cols-12 gap-6 overflow-hidden min-h-0">
                {/* Left Area: Video & Upload */}
                <div className="col-span-12 lg:col-span-8 flex flex-col space-y-6 overflow-hidden h-full">
                    {/* Visualizer: The Big Screen */}
                    <div className="flex-1 bg-black rounded-[2.5rem] overflow-hidden border border-white/10 relative shadow-2xl group min-h-0">
                        {file ? (
                            <video
                                ref={videoRef}
                                src={jobId ? `/api/forensics/video/${jobId}` : URL.createObjectURL(file)}
                                className="w-full h-full object-contain"
                                controls
                            />
                        ) : (
                            <div className="absolute inset-0 flex flex-col items-center justify-center bg-[radial-gradient(circle_at_center,_var(--tw-gradient-stops))] from-obsidian-900 to-black text-gray-600">
                                <motion.div
                                    animate={{ scale: [1, 1.05, 1] }}
                                    transition={{ repeat: Infinity, duration: 3 }}
                                    className="p-12 rounded-full bg-white/5 border border-white/10 mb-6"
                                >
                                    <FileVideo size={80} className="text-gold-500/20" />
                                </motion.div>
                                <h3 className="text-xl font-bold text-white mb-2 uppercase tracking-widest">Awaiting Footage Input</h3>
                                <p className="text-sm opacity-50 font-mono">POST-MORTEM ANALYSIS MODE ACTIVE</p>
                            </div>
                        )}

                        {/* Internal Overlay during scan */}
                        <AnimatePresence>
                            {(status === 'processing' || status === 'uploading') && (
                                <motion.div
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    exit={{ opacity: 0 }}
                                    className="absolute inset-0 bg-black/80 backdrop-blur-md z-30 flex flex-col items-center justify-center p-12 text-center"
                                >
                                    <div className="relative mb-8">
                                        <div className="w-24 h-24 border-2 border-gold-500/20 rounded-full"></div>
                                        <div className="absolute inset-0 border-t-2 border-gold-500 rounded-full animate-spin"></div>
                                        <div className="absolute inset-0 flex items-center justify-center text-gold-500 font-black text-xs">
                                            {progress}%
                                        </div>
                                    </div>
                                    <h2 className="text-2xl font-black text-white uppercase tracking-tighter mb-2">
                                        {status === 'uploading' ? 'Securely Uploading Footage' : 'Neural Scanning in Progress'}
                                    </h2>
                                    <p className="text-gray-400 font-mono text-xs max-w-sm">
                                        Frame-by-frame suspect search and biometric evidence extraction with NEURAL ENGINE V3 - AGENTIC CORE.
                                    </p>
                                </motion.div>
                            )}
                        </AnimatePresence>
                    </div>

                    {/* Interaction Strip */}
                    <div className="bg-obsidian-900/80 backdrop-blur-xl border border-white/5 p-6 rounded-[2rem] flex items-center justify-between">
                        <div className="flex items-center space-x-6">
                            <label className="group relative">
                                <input type="file" accept="video/*" onChange={handleFileChange} className="hidden" />
                                <div className="flex items-center space-x-3 px-6 py-3 bg-white/5 rounded-2xl border border-white/10 hover:border-gold-500/50 cursor-pointer transition-all">
                                    <Upload size={20} className="text-gold-500" />
                                    <span className="text-sm font-bold text-white uppercase">{file ? file.name : 'Choose File'}</span>
                                </div>
                            </label>

                            <button
                                onClick={handleStartAnalysis}
                                disabled={!file || status !== 'idle'}
                                className={`flex items-center space-x-3 px-8 py-3 rounded-2xl font-black uppercase transition-all ${!file || status !== 'idle'
                                    ? 'bg-white/5 text-gray-500 cursor-not-allowed'
                                    : 'bg-gold-600 hover:bg-gold-500 text-black shadow-lg shadow-gold-500/20 scale-100 hover:scale-105 active:scale-95'
                                    }`}
                            >
                                <Play size={20} />
                                <span>Inject & Analyze</span>
                            </button>
                        </div>

                        <div className="flex items-center space-x-3">
                            <div className="flex -space-x-2">
                                {[1, 2, 3].map(i => (
                                    <div key={i} className="w-8 h-8 rounded-full border-2 border-obsidian-900 bg-obsidian-800 flex items-center justify-center text-[10px] font-bold text-gold-500">
                                        <CheckCircle size={14} />
                                    </div>
                                ))}
                            </div>
                            <span className="text-xs font-bold text-gray-500 uppercase tracking-widest">Protocols Verified</span>
                        </div>
                    </div>
                </div>

                {/* Right Area: Forensic Reports List (Ascending) */}
                <div className="col-span-12 lg:col-span-4 flex flex-col bg-obsidian-900 border border-white/5 rounded-[2.5rem] overflow-hidden h-full shadow-2xl">
                    <div className="p-6 bg-white/5 border-b border-white/5 flex items-center justify-between">
                        <div>
                            <h3 className="text-lg font-black text-white uppercase tracking-tighter flex items-center">
                                <ShieldAlert className="text-red-500 mr-2" size={20} />
                                Forensic Report
                            </h3>
                            <p className="text-[10px] text-gray-500 font-mono">Sorted by chronology (Ascending)</p>
                        </div>
                        <CheckCircle className={status === 'completed' ? "text-green-500" : "text-gray-700"} size={20} />
                    </div>

                    <div className="flex-1 overflow-y-auto p-4 space-y-4 custom-scrollbar min-h-0">
                        {results.length === 0 ? (
                            <div className="flex flex-col items-center justify-center h-full opacity-20 text-center p-8">
                                <Clock size={48} className="mb-4" />
                                <p className="text-sm font-bold uppercase">No biological matches identified</p>
                                <p className="text-[10px] mt-2 font-mono">Start analysis to populate lab results</p>
                            </div>
                        ) : (
                            results.map((match, idx) => (
                                <motion.div
                                    key={match.id}
                                    initial={{ opacity: 0, scale: 0.95 }}
                                    animate={{ opacity: 1, scale: 1 }}
                                    transition={{ delay: idx * 0.05 }}
                                    onClick={() => jumpToTime(match)}
                                    className={`group p-4 bg-obsidian-800/50 border rounded-3xl cursor-pointer transition-all ${activeMatch?.id === match.id
                                        ? 'border-gold-500 shadow-lg shadow-gold-500/10 bg-gold-500/5'
                                        : 'border-white/5 hover:border-white/20'
                                        }`}
                                >
                                    <div className="flex space-x-4">
                                        {/* Screenshot Thumbnail */}
                                        <div className="relative w-24 h-24 rounded-2xl overflow-hidden border border-white/10 flex-shrink-0">
                                            <img
                                                src={match.screenshot}
                                                alt="Evidence"
                                                className="w-full h-full object-cover group-hover:scale-110 transition-transform duration-500"
                                            />
                                            <div className="absolute inset-0 bg-gradient-to-t from-black/80 to-transparent"></div>
                                            <div className="absolute bottom-2 left-2 flex items-center text-[8px] font-black text-white">
                                                <Camera size={8} className="mr-1" />
                                                SHOT {idx + 1}
                                            </div>
                                        </div>

                                        <div className="flex-1 flex flex-col justify-between">
                                            <div>
                                                <div className="flex justify-between items-start">
                                                    <h4 className="font-black text-white text-sm uppercase truncate max-w-[120px]">
                                                        {match.suspect}
                                                    </h4>
                                                    <span className="text-[10px] font-mono p-1 px-2 bg-black/40 rounded-lg text-gold-500">
                                                        {formatTime(match.time)}
                                                    </span>
                                                </div>
                                                <div className="flex items-center mt-1 space-x-2">
                                                    <div className="flex-1 h-1 bg-white/5 rounded-full overflow-hidden">
                                                        <div
                                                            className="h-full bg-gold-600"
                                                            style={{ width: `${match.confidence * 100}%` }}
                                                        ></div>
                                                    </div>
                                                    <span className="text-[9px] font-black text-gray-500">
                                                        {(match.confidence * 100).toFixed(0)}%
                                                    </span>
                                                </div>
                                            </div>

                                            <div className="flex items-center justify-between text-[10px] font-bold uppercase tracking-widest text-gray-500 mt-2">
                                                <span className="flex items-center">
                                                    <ChevronRight size={10} className="text-gold-500 mr-1" />
                                                    View Match
                                                </span>
                                                <span className="text-[8px] opacity-30">MATCH_ID: {match.id}</span>
                                            </div>
                                        </div>
                                    </div>
                                </motion.div>
                            ))
                        )}
                    </div>

                    {/* Sidebar Footer */}
                    <div className="p-6 bg-white/5 border-t border-white/5">
                        <button
                            disabled={results.length === 0}
                            onClick={handleExport}
                            className="w-full py-3 bg-white/5 hover:bg-white/10 border border-white/10 rounded-2xl text-[10px] font-black uppercase tracking-[0.2em] text-gray-400 transition-all flex items-center justify-center space-x-2"
                        >
                            <Download size={14} />
                            <span>Export Lab Report (.PDF)</span>
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default ForensicLab;
