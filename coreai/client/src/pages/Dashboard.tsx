import { useEffect, useState } from 'react';
import {
    Users,
    AlertTriangle,
    Activity,
    ArrowUpRight,
    Clock
} from 'lucide-react';
import api from '../services/api';

const StatCard = ({ icon: Icon, label, value, trend, trendUp }: any) => (
    <div className="glass-card p-6 rounded-2xl relative overflow-hidden">
        <div className="relative z-10">
            <div className="flex items-center justify-between mb-4">
                <div className="p-2 bg-white/5 rounded-lg text-gold-500">
                    <Icon size={24} />
                </div>
                {trend && (
                    <div className={`flex items-center text-xs font-bold ${trendUp ? 'text-green-400' : 'text-red-400'}`}>
                        {trend}
                        <ArrowUpRight size={14} className="ml-1" />
                    </div>
                )}
            </div>
            <h3 className="text-3xl font-bold text-white mb-1 font-display">{value}</h3>
            <p className="text-sm text-gray-400 tracking-wide uppercase">{label}</p>
        </div>
        <div className="absolute -bottom-4 -right-4 w-24 h-24 bg-gold-500/10 rounded-full blur-2xl"></div>
    </div>
);

const Dashboard = () => {
    const [stats, setStats] = useState({
        total_suspects: 0,
        enrolled_suspects: 0,
        total_alerts: 0,
        system_status: 'Offline',
        recent_alerts: []
    });

    useEffect(() => {
        const fetchStats = async () => {
            try {
                const response = await api.get('/dashboard/stats');
                setStats(response.data);
            } catch (error) {
                console.error("Failed to fetch dashboard stats", error);
            }
        };

        fetchStats();
        const interval = setInterval(fetchStats, 5000); // Poll every 5s
        return () => clearInterval(interval);
    }, []);

    return (
        <div className="space-y-8">
            {/* Header */}
            <div>
                <h2 className="text-3xl font-display font-bold text-white mb-2">Command Center</h2>
                <p className="text-gray-400">System overview and performance metrics</p>
            </div>

            {/* Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                <StatCard
                    icon={Users}
                    label="Total Suspects"
                    value={stats.total_suspects}
                />
                <StatCard
                    icon={Users}
                    label="Enrolled"
                    value={stats.enrolled_suspects}
                />
                <StatCard
                    icon={AlertTriangle}
                    label="Total Alerts"
                    value={stats.total_alerts}
                />
                <StatCard
                    icon={Activity}
                    label="System Status"
                    value={stats.system_status}
                />
            </div>

            {/* Split View: Activity & System */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* Activity Log */}
                <div className="lg:col-span-2 glass-panel rounded-2xl p-6">
                    <h3 className="text-xl font-bold text-white mb-6 flex items-center">
                        <Clock className="text-gold-500 mr-2" size={20} />
                        Recent Activity
                    </h3>
                    <div className="space-y-4">
                        {stats.recent_alerts && stats.recent_alerts.length > 0 ? (
                            stats.recent_alerts.map((alert: any, i: number) => (
                                <div key={i} className="flex items-center space-x-4 p-4 rounded-xl bg-white/5 border border-white/5 hover:border-gold-500/20 transition-colors">
                                    <div className={`w-2 h-2 rounded-full ${alert.type === 'VIP' ? 'bg-green-500' : 'bg-gold-500'}`}></div>
                                    <div className="flex-1">
                                        <p className="text-white font-medium">Suspect Detected: {alert.suspect}</p>
                                        <p className="text-xs text-gray-400">{alert.camera} • {alert.timestamp}</p>
                                    </div>
                                    <button className="px-3 py-1 text-xs bg-white/10 rounded hover:bg-white/20 transition-colors">
                                        View
                                    </button>
                                </div>
                            ))
                        ) : (
                            <div className="text-center py-10 text-gray-500">No recent activity detected</div>
                        )}
                    </div>
                </div>

                {/* System Status */}
                <div className="glass-panel rounded-2xl p-6">
                    <h3 className="text-xl font-bold text-white mb-6">Device Status</h3>
                    <div className="space-y-6">
                        <div className="space-y-2">
                            <div className="flex justify-between text-sm">
                                <span className="text-gray-300">Camera Feed 01</span>
                                <span className={stats.system_status === 'Operational' ? "text-green-400 font-bold" : "text-red-400 font-bold"}>
                                    {stats.system_status === 'Operational' ? 'Online' : 'Offline'}
                                </span>
                            </div>
                            <div className="h-2 bg-white/10 rounded-full overflow-hidden">
                                <div className={`h-full w-full rounded-full ${stats.system_status === 'Operational' ? 'bg-green-500' : 'bg-red-500'}`}></div>
                            </div>
                        </div>

                        <div className="space-y-2">
                            <div className="flex justify-between text-sm">
                                <span className="text-gray-300">AI Engine</span>
                                <span className="text-green-400 font-bold">Online</span>
                            </div>
                            <div className="h-2 bg-white/10 rounded-full overflow-hidden">
                                <div className="h-full w-full bg-green-500 rounded-full"></div>
                            </div>
                        </div>

                        <div className="space-y-2">
                            <div className="flex justify-between text-sm">
                                <span className="text-gray-300">Database Connection</span>
                                <span className="text-green-400 font-bold">Connected</span>
                            </div>
                            <div className="h-2 bg-white/10 rounded-full overflow-hidden">
                                <div className="h-full w-full bg-blue-500 rounded-full"></div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Dashboard;
