import { useState, useEffect } from 'react';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
    LayoutDashboard,
    Users,
    Cctv,
    LogOut,
    Menu,
    X,
    Settings,
    Search
} from 'lucide-react';
import clsx from 'clsx';

const SidebarItem = ({ icon: Icon, label, path, active }: any) => {
    const navigate = useNavigate();
    return (
        <button
            onClick={() => navigate(path)}
            className={clsx(
                "w-full flex items-center space-x-3 px-4 py-3 rounded-xl transition-all duration-200 group",
                active
                    ? "bg-gold-500/10 text-gold-500 border-r-2 border-gold-500"
                    : "text-gray-400 hover:bg-white/5 hover:text-white"
            )}
        >
            <Icon size={20} className={clsx(active ? "text-gold-500" : "text-gray-500 group-hover:text-white")} />
            <span className="font-medium">{label}</span>
        </button>
    );
};

const Layout = () => {
    const { logout, user } = useAuth();
    const navigate = useNavigate();
    const location = useLocation();
    const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

    const handleLogout = () => {
        logout();
        navigate('/login');
    };

    useEffect(() => {
        const requestPermissions = async () => {
            // 1. Notification Permission
            if ('Notification' in window && Notification.permission !== 'granted') {
                try {
                    await Notification.requestPermission();
                } catch (e) {
                    console.warn("Notification permission request failed", e);
                }
            }

            // 2. Camera/Microphone Permission
            if (window.isSecureContext && navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
                try {
                    // We request a stream to trigger the prompt, then immediately stop it
                    const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
                    stream.getTracks().forEach(track => track.stop());
                } catch (e) {
                    console.warn("Camera/Mic permission request failed or denied", e);
                }
            }

            // 3. Location Permission
            if ('geolocation' in navigator) {
                try {
                    navigator.geolocation.getCurrentPosition(
                        (position) => { /* Permission granted */ },
                        (error) => { console.warn("Location permission denied", error); }
                    );
                } catch (e) {
                    console.warn("Location permission request failed", e);
                }
            }
        };

        if (user) {
            requestPermissions();
        }
    }, [user]);

    const navItems = [
        { icon: LayoutDashboard, label: 'Dashboard', path: '/' },
        { icon: Cctv, label: 'Live Monitoring', path: '/monitor' },
        { icon: Users, label: 'Suspects Gallery', path: '/suspects' },
        { icon: Search, label: 'Forensic Lab', path: '/forensics' },
        { icon: Settings, label: 'Camera Setup', path: '/setup' },
    ];

    return (
        <div className="min-h-screen bg-obsidian-950 text-white flex overflow-hidden">
            {/* Sidebar */}
            <aside className={clsx(
                "fixed inset-y-0 left-0 z-50 w-64 bg-obsidian-900 border-r border-white/5 transform transition-transform duration-300 md:relative md:translate-x-0",
                mobileMenuOpen ? "translate-x-0" : "-translate-x-full"
            )}>
                <div className="h-full flex flex-col">
                    {/* Logo */}
                    <div className="p-6 border-b border-white/5">
                        <div className="flex items-center space-x-3">
                            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-gold-400 to-gold-700 flex items-center justify-center shadow-lg shadow-gold-500/20 overflow-hidden">
                                <img src="/logo.png" alt="Vizhi Logo" className="w-full h-full object-cover" />
                            </div>
                            <div>
                                <h1 className="text-xl font-display font-bold text-white tracking-wide">VIZHI</h1>
                                <p className="text-xs text-gold-500 uppercase tracking-widest">Surveillance</p>
                            </div>
                        </div>
                    </div>

                    {/* Nav */}
                    <nav className="flex-1 p-4 space-y-2 mt-4">
                        {navItems.map((item) => (
                            <SidebarItem
                                key={item.path}
                                {...item}
                                active={location.pathname === item.path}
                            />
                        ))}
                    </nav>

                    {/* User Profile */}
                    <div className="p-4 border-t border-white/5 bg-obsidian-900/50">
                        <div className="flex items-center justify-between mb-4">
                            <div className="flex items-center space-x-3">
                                <div className="w-8 h-8 rounded-full bg-gold-500/20 border border-gold-500/30 flex items-center justify-center text-gold-500 font-bold text-xs">
                                    {user?.username ? user.username.substring(0, 2).toUpperCase() : 'U'}
                                </div>
                                <div>
                                    <p className="text-sm font-medium text-white">{user?.username || 'User'}</p>
                                    <p className="text-xs text-gray-500 capitalize">{user?.role || 'Guest'}</p>
                                </div>
                            </div>
                        </div>
                        <button
                            onClick={handleLogout}
                            className="w-full flex items-center justify-center space-x-2 p-2 rounded-lg bg-red-500/10 text-red-400 hover:bg-red-500/20 transition-colors text-sm font-medium"
                        >
                            <LogOut size={16} />
                            <span>Sign Out</span>
                        </button>
                    </div>
                </div>
            </aside >

            {/* Main Content */}
            < main className="flex-1 flex flex-col h-screen overflow-hidden relative" >
                {/* Mobile Header */}
                < header className="md:hidden h-16 border-b border-white/5 flex items-center justify-between px-4 bg-obsidian-900" >
                    <div className="flex items-center space-x-3">
                        <img src="/logo.png" alt="Logo" className="w-8 h-8 rounded border border-gold-500/50" />
                        <span className="font-display font-bold text-lg">VIZHI</span>
                    </div>
                    <button onClick={() => setMobileMenuOpen(!mobileMenuOpen)} className="text-gray-400">
                        {mobileMenuOpen ? <X /> : <Menu />}
                    </button>
                </header >

                {/* Content Area */}
                < div className="flex-1 overflow-y-auto p-4 md:p-8 bg-black/20" >
                    <Outlet />
                </div >
            </main >

            {/* Mobile Overlay */}
            {
                mobileMenuOpen && (
                    <div
                        className="fixed inset-0 bg-black/50 backdrop-blur-sm z-40 md:hidden"
                        onClick={() => setMobileMenuOpen(false)}
                    />
                )
            }
        </div >
    );
};

export default Layout;
