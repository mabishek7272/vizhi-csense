import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import { Lock, User, Eye, EyeOff } from 'lucide-react';
import { motion } from 'framer-motion';

const Login: React.FC = () => {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const { login } = useAuth();
    const navigate = useNavigate();

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');

        try {
            const response = await api.post('/auth/login', { username, password });
            if (response.data.success) {
                // Backend returns user as string, construct object
                const userObj = {
                    username: typeof response.data.user === 'string' ? response.data.user : response.data.user.username,
                    role: 'Admin' // Default role since backend doesn't return it
                };
                login(response.data.token, userObj);
                navigate('/');
            }
        } catch (err: any) {
            setError(err.response?.data?.message || 'Login failed');
            // Shake effect on error could be added here
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center bg-obsidian-950 overflow-hidden relative">
            {/* Animated Background Effects */}
            <div className="absolute inset-0 z-0">
                {/* Neon Rings */}
                <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
                    className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] rounded-full border border-gold-500/20 shadow-[0_0_100px_rgba(212,175,55,0.1)]"
                />
                <motion.div
                    animate={{ rotate: -360 }}
                    transition={{ duration: 15, repeat: Infinity, ease: "linear" }}
                    className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[450px] h-[450px] rounded-full border-t border-b border-gold-500/40"
                />
                <motion.div
                    animate={{ rotate: 180 }}
                    transition={{ duration: 25, repeat: Infinity, ease: "linear" }}
                    className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[750px] h-[750px] rounded-full border-r border-l border-cyan-500/20"
                />

                {/* Floating Particles */}
                {[...Array(20)].map((_, i) => (
                    <motion.div
                        key={i}
                        className="absolute w-1 h-1 bg-gold-400 rounded-full"
                        initial={{
                            x: Math.random() * window.innerWidth,
                            y: Math.random() * window.innerHeight,
                            opacity: 0
                        }}
                        animate={{
                            y: [null, Math.random() * -100],
                            opacity: [0, 1, 0]
                        }}
                        transition={{
                            duration: Math.random() * 5 + 5,
                            repeat: Infinity,
                            delay: Math.random() * 5
                        }}
                    />
                ))}

                <div className="absolute inset-0 bg-obsidian-950/80 backdrop-blur-[2px]"></div>
            </div>

            <motion.div
                initial={{ opacity: 0, scale: 0.9, y: 20 }}
                animate={{ opacity: 1, scale: 1, y: 0 }}
                transition={{ duration: 0.5 }}
                className="relative z-10 w-full max-w-md p-8 glass-panel rounded-2xl border-t border-gold-500/20 shadow-2xl shadow-gold-900/20"
            >
                <div className="text-center mb-10">
                    <motion.div
                        initial={{ scale: 0 }}
                        animate={{ scale: 1 }}
                        transition={{ type: "spring", stiffness: 260, damping: 20, delay: 0.1 }}
                        className="inline-flex items-center justify-center w-24 h-24 rounded-full bg-gold-900/20 border border-gold-500/30 mb-6 shadow-[0_0_30px_rgba(212,175,55,0.2)] overflow-hidden p-4 relative group"
                    >
                        <div className="absolute inset-0 rounded-full border border-gold-500/50 animate-ping opacity-20"></div>
                        <img src="/logo.png" alt="Vizhi Security" className="w-full h-full object-contain relative z-10" />
                    </motion.div>
                    <motion.h1
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.2 }}
                        className="text-3xl font-display font-bold text-white mb-2 tracking-wider"
                    >
                        ACCESS CONTROL
                    </motion.h1>
                    <p className="text-gold-500/60 text-sm tracking-widest uppercase">Vizhi Surveillance System v3.0</p>
                </div>

                {error && (
                    <motion.div
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        className="mb-6 p-4 bg-red-900/20 border border-red-500/30 rounded-lg text-red-200 text-sm flex items-center"
                    >
                        <span className="mr-2">⚠️</span> {error}
                    </motion.div>
                )}

                <form onSubmit={handleSubmit} className="space-y-6">
                    <div className="space-y-2">
                        <label className="text-xs font-semibold text-gold-500 uppercase tracking-wider ml-1">Username</label>
                        <div className="relative group">
                            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-gray-500 group-focus-within:text-gold-500 transition-colors">
                                <User size={18} />
                            </div>
                            <input
                                type="text"
                                value={username}
                                onChange={(e) => setUsername(e.target.value)}
                                className="block w-full pl-10 pr-3 py-3 bg-obsidian-900/50 border border-obsidian-700 rounded-lg focus:ring-2 focus:ring-gold-500/50 focus:border-gold-500 text-white placeholder-gray-600 transition-all outline-none"
                                placeholder="Enter system ID"
                            />
                        </div>
                    </div>

                    <div className="space-y-2">
                        <label className="text-xs font-semibold text-gold-500 uppercase tracking-wider ml-1">Password</label>
                        <div className="relative group">
                            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-gray-500 group-focus-within:text-gold-500 transition-colors">
                                <Lock size={18} />
                            </div>
                            <input
                                type={showPassword ? "text" : "password"}
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                className="block w-full pl-10 pr-10 py-3 bg-obsidian-900/50 border border-obsidian-700 rounded-lg focus:ring-2 focus:ring-gold-500/50 focus:border-gold-500 text-white placeholder-gray-600 transition-all outline-none"
                                placeholder="••••••••"
                            />
                            <button
                                type="button"
                                onClick={() => setShowPassword(!showPassword)}
                                className="absolute inset-y-0 right-0 pr-3 flex items-center text-gray-500 hover:text-white transition-colors"
                            >
                                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                            </button>
                        </div>
                    </div>

                    <motion.button
                        whileHover={{ scale: 1.02, boxShadow: "0 0 20px rgba(212,175,55,0.4)" }}
                        whileTap={{ scale: 0.98 }}
                        type="submit"
                        className="w-full py-3.5 bg-gradient-to-r from-gold-600 to-gold-500 text-obsidian-950 font-bold rounded-lg shadow-lg shadow-gold-900/30 transition-all duration-300"
                    >
                        INITIALIZE SESSION
                    </motion.button>
                </form>

                <div className="mt-8 text-center flex justify-center space-x-4">
                    <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></div>
                    <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse delay-75"></div>
                    <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse delay-150"></div>
                </div>
            </motion.div>
        </div>
    );
};

export default Login;
