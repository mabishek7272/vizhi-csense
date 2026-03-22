import { useState, useEffect } from 'react';
import { Trash2, Shield, Activity } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import api from '../services/api';

const Alerts = () => {
    const [alerts, setAlerts] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);

    const fetchAlerts = async () => {
        try {
            const res = await api.get('/dashboard/stats');
            setAlerts(res.data.recent_alerts || []);
        } catch (error) {
            console.error("Alerts fetching faulted", error);
        } finally {
            setLoading(false);
        }
    };

    const clearAlerts = async () => {
        try {
            await api.post('/monitoring/clear-alerts');
            setAlerts([]);
        } catch (error) {
            console.error(error);
        }
    };

    useEffect(() => {
        fetchAlerts();
        const interval = setInterval(fetchAlerts, 3000);
        return () => clearInterval(interval);
    }, []);

    return (
        <div className="space-y-6">
            <header className="flex justify-between items-center">
                <div>
                    <h2 className="text-2xl font-display font-black tracking-tighter uppercase italic text-white flex items-center">
                        Threat Log
                        <div className="w-2 h-2 rounded-full bg-red-500 animate-ping ml-3"></div>
                    </h2>
                    <p className="text-[10px] font-bold text-gray-500 tracking-widest uppercase">Intelligent Alert History</p>
                </div>
                <button
                    onClick={clearAlerts}
                    className="w-12 h-12 rounded-2xl bg-white/5 border border-white/10 flex items-center justify-center text-gray-500 active:bg-red-500/10 active:text-red-500 transition-all"
                >
                    <Trash2 size={20} />
                </button>
            </header>

            <div className="space-y-4">
                {loading ? (
                    <div className="flex flex-col items-center justify-center h-64 text-gray-800">
                        <Activity size={32} className="animate-spin opacity-20 mb-4" />
                        <span className="text-[8px] font-black uppercase tracking-[0.4em]">Querying Node Logs</span>
                    </div>
                ) : alerts.length === 0 ? (
                    <div className="flex flex-col items-center justify-center h-64 text-gray-800 text-center px-12">
                        <Shield size={32} className="opacity-10 mb-4 shadow-2xl" />
                        <span className="text-[8px] font-black uppercase tracking-[0.2em] opacity-40">Zero Active Threats Detected in Cycle</span>
                    </div>
                ) : (
                    <AnimatePresence>
                        {alerts.map((alert: any, idx: number) => (
                            <motion.div
                                initial={{ opacity: 0, y: 10 }}
                                animate={{ opacity: 1, y: 0 }}
                                key={idx}
                                className={`card flex items-start space-x-4 border-l-4 ${alert.category === 'vip' ? 'border-l-green-500 bg-green-500/[0.02]' : 'border-l-red-600 bg-red-600/[0.02]'
                                    }`}
                            >
                                <div className={`w-14 h-14 rounded-2xl flex-shrink-0 bg-black flex items-center justify-center shadow-lg border border-white/5 relative overflow-hidden group`}>
                                    <img
                                        src={`/api/alerts/image/${alert.id}`}
                                        onError={(e) => (e.currentTarget.src = 'https://via.placeholder.com/100')}
                                        className="w-full h-full object-cover group-active:scale-150 transition-transform"
                                        alt="Capture"
                                    />
                                </div>
                                <div className="flex-1 min-w-0">
                                    <div className="flex justify-between items-start">
                                        <h4 className={`font-black text-sm uppercase tracking-tight ${alert.category === 'vip' ? 'text-green-500' : 'text-red-500'
                                            }`}>
                                            {alert.suspect}
                                        </h4>
                                        <span className="text-[10px] font-mono text-gray-600">{alert.timestamp.split(' ')[1]}</span>
                                    </div>
                                    <p className="text-[10px] text-gray-400 mt-1 font-bold">DETECTED ON {alert.camera.toUpperCase()}</p>
                                    <div className="flex items-center space-x-3 mt-3">
                                        <div className="px-2 py-0.5 bg-white/5 rounded-md text-[8px] font-black text-gray-500 tracking-widest border border-white/10 uppercase">
                                            CONF: {(alert.confidence * 100).toFixed(0)}%
                                        </div>
                                        <div className={`px-2 py-0.5 rounded-md text-[8px] font-black tracking-widest border uppercase ${alert.category === 'vip' ? 'bg-green-500/10 text-green-500 border-green-500/20' : 'bg-red-500/10 text-red-500 border-red-500/20'
                                            }`}>
                                            {alert.category === 'vip' ? 'VIP GALE' : 'SECURE L2'}
                                        </div>
                                    </div>
                                </div>
                            </motion.div>
                        ))}
                    </AnimatePresence>
                )}
            </div>

            {alerts.length > 0 && (
                <div className="flex items-center justify-center py-10 opacity-20">
                    <div className="flex space-x-1">
                        {[0, 1, 2, 3].map(i => <div key={i} className="w-1 h-1 rounded-full bg-red-500"></div>)}
                    </div>
                </div>
            )}
        </div>
    );
};

export default Alerts;
