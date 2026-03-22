import { useState, useEffect } from 'react';
import Login from './components/Login';
import MobileAgent from './components/MobileAgent';
import ServerFeeds from './components/ServerFeeds';
import EnrollSuspect from './components/EnrollSuspect';
import Dashboard from './components/Dashboard';
import { ArrowLeft } from 'lucide-react';
import axios from 'axios';
import './mobile.css';

// CONFIG: Point to your Cloud Server
const API_URL = 'http://103.118.158.161/api';

// ENABLE COOKIES for Session Auth
axios.defaults.withCredentials = true;

type View = 'dashboard' | 'agent' | 'feeds' | 'enroll';

function App() {
    const [sessionActive, setSessionActive] = useState(false);
    const [currentView, setCurrentView] = useState<View>('dashboard');
    const [user, setUser] = useState<string | null>(localStorage.getItem('vfocus_user'));

    // Load Token on Startup
    useEffect(() => {
        const token = localStorage.getItem('vfocus_token');
        if (token) {
            axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
            setSessionActive(true);
        }
    }, []);

    const handleLogin = () => {
        // login logic is handled in Login.tsx and it calls onLogin(true)
        setSessionActive(true);
        const savedUser = localStorage.getItem('vfocus_user');
        if (savedUser) setUser(JSON.parse(savedUser));
    };

    const handleLogout = () => {
        setSessionActive(false);
        setUser(null);
        localStorage.removeItem('vfocus_token');
        localStorage.removeItem('vfocus_user');
        setCurrentView('dashboard');
        delete axios.defaults.headers.common['Authorization'];
    };

    if (!sessionActive) {
        return <Login onLogin={handleLogin} apiUrl={API_URL} />;
    }

    if (currentView === 'dashboard') {
        return <Dashboard user={user} onLogout={handleLogout} onSelect={setCurrentView} />;
    }

    // Wrap features with a "Back to Dashboard" layout
    return (
        <div className="flex flex-col h-screen bg-black">
            {/* Simple Top Bar for Sub-pages */}
            <div className="flex items-center p-4 bg-black border-b border-gray-800 z-10">
                <button onClick={() => setCurrentView('dashboard')} className="text-white p-2">
                    <ArrowLeft size={24} />
                </button>
                <div className="ml-4 font-bold text-white uppercase tracking-wider">
                    {currentView === 'agent' && 'Live Identification'}
                    {currentView === 'feeds' && 'IP Camera Monitoring'}
                    {currentView === 'enroll' && 'New Target Profile'}
                </div>
            </div>

            <div className="flex-1 overflow-y-auto">
                {currentView === 'agent' && <MobileAgent apiUrl={API_URL} />}
                {currentView === 'feeds' && <ServerFeeds apiUrl={API_URL} />}
                {currentView === 'enroll' && <EnrollSuspect apiUrl={API_URL} onSuccess={() => setCurrentView('dashboard')} />}
            </div>
        </div>
    );
}

export default App;
