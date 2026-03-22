import React, { useState, useEffect } from 'react';
import { Settings, Save, Camera, RefreshCw, Key, Copy, Check } from 'lucide-react';
import api from '../services/api';

const CameraSetup = () => {
    const [config, setConfig] = useState({
        id: null as number | null,
        url: '',
        source_type: 'ip_camera',
        name: 'Main Camera'
    });
    const [loading, setLoading] = useState(false);
    const [testing, setTesting] = useState(false);
    const [msg, setMsg] = useState({ type: '', text: '' });
    const [token, setToken] = useState('');
    const [tokenLoading, setTokenLoading] = useState(false);
    const [copied, setCopied] = useState(false);

    useEffect(() => {
        fetchConfig();
    }, []);

    const fetchConfig = async () => {
        try {
            const res = await api.get('/monitoring/config');
            if (res.data.success) {
                setConfig({
                    id: res.data.config.id || null,
                    url: res.data.config.url || '',
                    source_type: res.data.config.source_type || 'ip_camera',
                    name: res.data.config.name || 'Main Camera'
                });
            }
        } catch (error) {
            console.error(error);
        }
    };

    const handleSave = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        try {
            await api.post('/monitoring/config', config);
            setMsg({ type: 'success', text: 'Configuration saved successfully' });
        } catch (error) {
            setMsg({ type: 'error', text: 'Failed to save configuration' });
        } finally {
            setLoading(false);
        }
    };

    const handleTest = async () => {
        setTesting(true);
        try {
            // Use the dedicated test endpoint
            const res = await api.post('/monitoring/test-connection', { url: config.url });

            if (res.data.success) {
                setMsg({ type: 'success', text: 'Connection successful' });
            } else {
                setMsg({ type: 'error', text: res.data.message });
            }
        } catch (error: any) {
            setMsg({ type: 'error', text: error.response?.data?.message || 'Connection failed' });
        } finally {
            setTesting(false);
        }
    };


    const handleGenerateToken = async () => {
        setTokenLoading(true);
        try {
            const res = await api.post('/generate-token', {});
            if (res.data.success) {
                setToken(res.data.token);
            } else {
                setMsg({ type: 'error', text: 'Failed to generate token' });
            }
        } catch (error) {
            setMsg({ type: 'error', text: 'Failed to generate token' });
        } finally {
            setTokenLoading(false);
        }
    };

    const handleCopyToken = () => {
        navigator.clipboard.writeText(token);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    return (
        <div className="max-w-2xl mx-auto space-y-6">
            <h2 className="text-3xl font-display font-bold text-white mb-6">Camera Setup</h2>

            <div className="glass-panel p-8 rounded-2xl">
                <form onSubmit={handleSave} className="space-y-6">
                    <div>
                        <label className="block text-gray-400 mb-2 text-sm">Camera Name</label>
                        <input
                            type="text"
                            value={config.name}
                            onChange={(e) => setConfig({ ...config, name: e.target.value })}
                            className="w-full bg-obsidian-900 border border-white/10 rounded-lg px-4 py-3 text-white focus:border-gold-500/50 outline-none"
                        />
                    </div>

                    <div>
                        <label className="block text-gray-400 mb-2 text-sm">Source Type</label>
                        <div className="grid grid-cols-3 gap-4">
                            {['ip_camera', 'webcam', 'rtsp'].map((type) => (
                                <button
                                    key={type}
                                    type="button"
                                    onClick={() => setConfig({ ...config, source_type: type })}
                                    className={`py-3 px-4 rounded-lg border text-sm font-medium capitalize transition-all ${config.source_type === type
                                        ? 'bg-gold-500/20 border-gold-500 text-gold-500'
                                        : 'bg-white/5 border-transparent text-gray-400 hover:bg-white/10'
                                        }`}
                                >
                                    {type.replace('_', ' ')}
                                </button>
                            ))}
                        </div>
                    </div>

                    <div>
                        <label className="block text-gray-400 mb-2 text-sm">Stream URL / Device ID</label>
                        <div className="relative">
                            <input
                                type="text"
                                value={config.url}
                                onChange={(e) => setConfig({ ...config, url: e.target.value })}
                                placeholder={config.source_type === 'webcam' ? '0' : 'http://192.168.1.100:8080/video'}
                                className="w-full bg-obsidian-900 border border-white/10 rounded-lg pl-10 pr-4 py-3 text-white focus:border-gold-500/50 outline-none font-mono text-sm"
                            />
                            <Camera size={18} className="absolute left-3 top-3.5 text-gray-500" />
                        </div>
                        <p className="text-xs text-gray-500 mt-2">
                            For IP Cameras, verify the MJPEG or RTSP endpoint URL.
                        </p>
                    </div>

                    {msg.text && (
                        <div className={`p-4 rounded-lg flex items-center ${msg.type === 'success' ? 'bg-green-500/10 text-green-400' : 'bg-red-500/10 text-red-400'
                            }`}>
                            {msg.type === 'success' ? <RefreshCw size={18} className="mr-2" /> : <Settings size={18} className="mr-2" />}
                            {msg.text}
                        </div>
                    )}

                    <div className="flex space-x-4 pt-4 border-t border-white/5">
                        <button
                            type="button"
                            onClick={handleTest}
                            disabled={testing || !config.url}
                            className="flex-1 py-3 bg-white/5 hover:bg-white/10 text-white font-bold rounded-lg transition-colors disabled:opacity-50"
                        >
                            {testing ? 'Connecting...' : 'Test Connection'}
                        </button>
                        <button
                            type="submit"
                            disabled={loading}
                            className="flex-1 py-3 bg-gold-600 hover:bg-gold-500 text-black font-bold rounded-lg shadow-lg shadow-gold-500/20 transition-colors flex items-center justify-center"
                        >
                            <Save size={18} className="mr-2" />
                            Save Configuration
                        </button>
                    </div>
                </form>
            </div>

            {/* Token Generator Section */}
            <div className="glass-panel p-8 rounded-2xl border-2 border-gold-500/20">
                <div className="flex items-center mb-4">
                    <Key className="text-gold-500 mr-3" size={24} />
                    <h3 className="text-xl font-bold text-white">Windows Agent Token</h3>
                </div>
                <p className="text-gray-400 text-sm mb-4">
                    Generate authentication token for the Windows streaming agent. Use this token to connect remote cameras to the cloud.
                </p>

                {token ? (
                    <div className="space-y-3">
                        <div className="relative">
                            <input
                                type="text"
                                value={token}
                                readOnly
                                className="w-full bg-obsidian-900 border border-white/10 rounded-lg px-4 py-3 text-white font-mono text-xs pr-12"
                            />
                            <button
                                onClick={handleCopyToken}
                                className="absolute right-2 top-2 p-2 bg-gold-500/20 hover:bg-gold-500/30 rounded-lg transition-colors"
                            >
                                {copied ? <Check size={16} className="text-green-500" /> : <Copy size={16} className="text-gold-500" />}
                            </button>
                        </div>
                        <button
                            onClick={handleGenerateToken}
                            disabled={tokenLoading}
                            className="w-full py-2 bg-white/5 hover:bg-white/10 text-white text-sm font-medium rounded-lg transition-colors"
                        >
                            Generate New Token
                        </button>
                    </div>
                ) : (
                    <button
                        onClick={handleGenerateToken}
                        disabled={tokenLoading}
                        className="w-full py-3 bg-gold-600 hover:bg-gold-500 text-black font-bold rounded-lg shadow-lg shadow-gold-500/20 transition-colors flex items-center justify-center"
                    >
                        <Key size={18} className="mr-2" />
                        {tokenLoading ? 'Generating...' : 'Generate Token'}
                    </button>
                )}
            </div>
        </div>
    );
};

export default CameraSetup;
