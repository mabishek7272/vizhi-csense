import React, { useState } from 'react';
// import { Lock, User } from 'lucide-react';
import axios from 'axios';
import '../mobile.css';

interface LoginProps {
    onLogin: (success: boolean) => void;
    apiUrl: string;
}

export default function Login({ onLogin, apiUrl }: LoginProps) {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');
        setLoading(true);

        try {
            // Note: Server app.py endpoint is /login, not /auth/login
            const res = await axios.post(`${apiUrl.replace('/api', '')}/login`, { username, password });
            if (res.data.success) {
                // STORE TOKEN AND USER
                localStorage.setItem('vfocus_token', res.data.token);
                localStorage.setItem('vfocus_user', JSON.stringify(res.data.user));

                // Set global header immediately
                axios.defaults.headers.common['Authorization'] = `Bearer ${res.data.token}`;

                onLogin(true);
            }
        } catch (err: any) {
            console.error(err);
            setError(err.response?.data?.message || 'Connection Failed. Check Server.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="auth-container">
            <div className="logo-container mb-12 text-center">
                <h1 className="logo-title text-5xl font-black tracking-tighter text-white mb-2">
                    vFocus<span className="text-gold">AI</span>
                </h1>
                <p className="logo-subtitle text-xs text-gray-500 tracking-[0.3em] font-bold">SECURE MOBILE TERMINAL</p>
            </div>

            <form onSubmit={handleSubmit} className="w-full">
                <div className="input-group">
                    <label className="input-label">Operator ID</label>
                    <input
                        type="text"
                        value={username}
                        onChange={e => setUsername(e.target.value)}
                        className="auth-input"
                        placeholder="admin"
                    />
                </div>

                <div className="input-group">
                    <label className="input-label">Access Key</label>
                    <input
                        type="password"
                        value={password}
                        onChange={e => setPassword(e.target.value)}
                        className="auth-input"
                        placeholder="••••••••"
                    />
                </div>

                {error && (
                    <div className="error-box animate-in fade-in slide-in-from-bottom-2">
                        {error}
                    </div>
                )}

                <button
                    type="submit"
                    disabled={loading}
                    className="submit-btn mt-6"
                >
                    {loading ? 'CONNECTING...' : 'INITIALIZE SESSION'}
                </button>

                <p className="text-center text-gray-700 text-[10px] mt-8 font-mono">
                    SERVER: {apiUrl.replace('http://', '').replace('/api', '')}
                </p>
            </form>
        </div>
    );
}
