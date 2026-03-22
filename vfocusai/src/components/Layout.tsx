import { motion } from 'framer-motion';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { Monitor, Users, Bell, LogOut, Shield } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const Layout = () => {
    const { logout } = useAuth();
    const location = useLocation();

    const navItems = [
        { path: '/', icon: Monitor, label: 'Live' },
        { path: '/suspects', icon: Users, label: 'Identify' },
        { path: '/alerts', icon: Bell, label: 'Alerts' },
    ];

    return (
        <div className="min-h-screen bg-obsidian-950 pb-24">
            {/* Top Bar */}
            <div className="flex items-center justify-between px-6 pt-8 pb-4 sticky top-0 bg-obsidian-950/80 backdrop-blur-md z-40">
                <div className="flex items-center space-x-2">
                    <div className="w-8 h-8 rounded-lg bg-gold-600 flex items-center justify-center">
                        <Shield className="text-black" size={18} />
                    </div>
                    <span className="font-display font-black tracking-tighter italic text-xl uppercase">vFocus</span>
                </div>
                <button
                    onClick={logout}
                    className="p-3 bg-white/5 border border-white/10 rounded-xl text-gray-500 active:bg-red-500/10 active:text-red-500 transition-all"
                >
                    <LogOut size={20} />
                </button>
            </div>

            <main className="px-6 py-4">
                <Outlet />
            </main>

            {/* Bottom Mobile Navigation */}
            <nav className="mobile-nav">
                {navItems.map((item) => {
                    const isActive = location.pathname === item.path;
                    return (
                        <NavLink
                            key={item.path}
                            to={item.path}
                            className="relative flex flex-col items-center justify-center w-16 h-16 group"
                        >
                            <item.icon
                                size={24}
                                className={`transition-all ${isActive ? 'text-gold-500 scale-110' : 'text-gray-500 group-active:scale-90'}`}
                            />
                            {isActive && (
                                <motion.div
                                    layoutId="nav-active"
                                    className="absolute -bottom-1 w-1 h-1 bg-gold-500 rounded-full"
                                />
                            )}
                        </NavLink>
                    );
                })}
            </nav>
        </div>
    );
};

export default Layout;
