import { LogOut, Scan, UserPlus, Radio, ChevronRight, Shield } from 'lucide-react';
import '../mobile.css';

interface DashboardProps {
    user: string | null;
    onLogout: () => void;
    onSelect: (view: 'agent' | 'feeds' | 'enroll') => void;
}

export default function Dashboard({ user, onLogout, onSelect }: DashboardProps) {
    return (
        <div className="app-container">
            {/* HEADER */}
            <div className="app-header">
                <div>
                    <h1 className="brand-title">vFocus <span className="brand-gold">AI</span></h1>
                    <div className="user-badge mt-2">UNIT: {user?.split('@')[0].toUpperCase()}</div>
                </div>
                <button onClick={onLogout} className="text-gray-500 hover:text-white">
                    <LogOut size={20} />
                </button>
            </div>

            {/* STATUS WIDGET */}
            <div className="status-widget">
                <div>
                    <div className="status-label">System Status</div>
                    <div className="status-value mt-1">
                        <div className="live-dot"></div>
                        SECURE CONNECTION ESTABLISHED
                    </div>
                </div>
                <Shield size={20} className="text-gray-700" />
            </div>

            {/* MAIN MENU */}
            <div className="dashboard-grid">

                <button className="menu-card" onClick={() => onSelect('agent')}>
                    <div className="menu-icon-box">
                        <Scan size={24} />
                    </div>
                    <div className="menu-text text-left">
                        <h3 className="menu-title">Live ID Scanner</h3>
                        <p className="menu-desc">Real-time facial recognition</p>
                    </div>
                    <ChevronRight size={16} className="text-gray-700" />
                </button>

                <button className="menu-card" onClick={() => onSelect('enroll')}>
                    <div className="menu-icon-box">
                        <UserPlus size={24} />
                    </div>
                    <div className="menu-text text-left">
                        <h3 className="menu-title">Suspect Registration</h3>
                        <p className="menu-desc">Create new target profiles</p>
                    </div>
                    <ChevronRight size={16} className="text-gray-700" />
                </button>

                <button className="menu-card" onClick={() => onSelect('feeds')}>
                    <div className="menu-icon-box">
                        <Radio size={24} />
                    </div>
                    <div className="menu-text text-left">
                        <h3 className="menu-title">Net Monitoring</h3>
                        <p className="menu-desc">Connect IP Camera Streams</p>
                    </div>
                    <ChevronRight size={16} className="text-gray-700" />
                </button>

            </div>

            <div className="mt-auto text-center">
                <p className="text-[10px] text-gray-800 uppercase tracking-widest">vFocus AI Edge Client v1.2</p>
            </div>
        </div>
    );
}
