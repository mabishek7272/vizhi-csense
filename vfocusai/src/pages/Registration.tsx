import React, { useState, useEffect } from 'react';
import { UserPlus, Camera, CheckCircle2, Loader2, ChevronRight } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import api from '../services/api';

const Registration = () => {
    const [suspects, setSuspects] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);
    const [showWizard, setShowWizard] = useState(false);
    const [step, setStep] = useState(1);

    // Form State
    const [name, setName] = useState('');
    const [category, setCategory] = useState<'suspect' | 'vip'>('suspect');
    const [capturedImages, setCapturedImages] = useState<string[]>([]);
    const [registering, setRegistering] = useState(false);

    const fetchSuspects = async () => {
        try {
            const res = await api.get('/suspects');
            setSuspects(res.data.data || []);
        } catch (error) {
            console.error("Failed to fetch", error);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchSuspects();
    }, []);

    const handleCreateProfile = async () => {
        if (!name) return alert("Identify Subject Name");
        setStep(2);
    };

    const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files) {
            Array.from(e.target.files).forEach(file => {
                const reader = new FileReader();
                reader.onloadend = () => {
                    setCapturedImages(prev => [...prev, reader.result as string]);
                };
                reader.readAsDataURL(file);
            });
        }
    };

    const handleRegister = async () => {
        setRegistering(true);
        try {
            // 1. Create suspect
            const suspectRes = await api.post('/suspects', { name, category });
            const suspectId = suspectRes.data.id;

            // 2. Upload images
            for (const base64Img of capturedImages) {
                const blob = await (await fetch(base64Img)).blob();
                const formData = new FormData();
                formData.append('file', blob, 'capture.jpg');
                await api.post(`/suspects/${suspectId}/images`, formData);
            }

            // 3. Enroll
            await api.post('/enroll');

            setShowWizard(false);
            setStep(1);
            setName('');
            setCapturedImages([]);
            fetchSuspects();
        } catch (error) {
            alert("Registration Fault");
        } finally {
            setRegistering(false);
        }
    };

    return (
        <div className="space-y-6">
            <header className="flex justify-between items-center">
                <div>
                    <h2 className="text-2xl font-display font-black tracking-tighter uppercase italic text-white">Registry</h2>
                    <p className="text-[10px] font-bold text-gray-500 tracking-widest uppercase">Subject Database Management</p>
                </div>
                <button
                    onClick={() => setShowWizard(true)}
                    className="w-12 h-12 rounded-2xl bg-gold-600 flex items-center justify-center text-black shadow-xl shadow-gold-600/20 active:scale-90 transition-all"
                >
                    <UserPlus size={24} />
                </button>
            </header>

            {/* Suspect List */}
            <div className="space-y-4">
                {loading ? (
                    <div className="flex h-32 items-center justify-center text-gray-600 font-bold uppercase text-[10px] tracking-[0.3em]">Querying Database...</div>
                ) : (
                    suspects.map((s: any) => (
                        <motion.div
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            key={s.id}
                            className="card flex items-center justify-between group"
                        >
                            <div className="flex items-center space-x-4">
                                <div className={`w-12 h-12 rounded-full flex items-center justify-center font-black text-xl italic ${s.category === 'vip' ? 'bg-green-500/10 text-green-500' : 'bg-gold-500/10 text-gold-500'
                                    }`}>
                                    {s.name.substring(0, 1).toUpperCase()}
                                </div>
                                <div>
                                    <h4 className="text-white font-bold tracking-tight uppercase">{s.name}</h4>
                                    <div className="flex items-center space-x-2 mt-0.5">
                                        <span className={`text-[8px] font-black uppercase tracking-widest ${s.category === 'vip' ? 'text-green-500' : 'text-red-500'
                                            }`}>
                                            {s.category}
                                        </span>
                                        <span className="text-[8px] text-gray-600 font-bold uppercase font-mono tracking-tighter">Verified</span>
                                    </div>
                                </div>
                            </div>
                            <button className="p-3 text-gray-700 hover:text-red-500 transition-colors">
                                <ChevronRight size={18} />
                            </button>
                        </motion.div>
                    ))
                )}
            </div>

            {/* Registration Wizard */}
            <AnimatePresence>
                {showWizard && (
                    <div className="fixed inset-0 z-[60] bg-obsidian-950 px-6 py-12 flex flex-col">
                        <header className="flex justify-between items-center mb-12">
                            <h3 className="text-xl font-black uppercase tracking-tighter italic">Subject Enrollment</h3>
                            <button onClick={() => setShowWizard(false)} className="text-gray-500 font-bold">CANCEL</button>
                        </header>

                        {step === 1 ? (
                            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex-1 flex flex-col justify-center space-y-8">
                                <div className="space-y-3">
                                    <label className="text-[10px] font-black text-gold-500 uppercase tracking-widest">Full Identify</label>
                                    <input
                                        type="text"
                                        value={name}
                                        onChange={(e) => setName(e.target.value)}
                                        className="input-mobile w-full text-lg"
                                        placeholder="Enter subject name"
                                    />
                                </div>
                                <div className="space-y-3">
                                    <label className="text-[10px] font-black text-gold-500 uppercase tracking-widest">Classification</label>
                                    <div className="grid grid-cols-2 gap-4">
                                        <button
                                            onClick={() => setCategory('suspect')}
                                            className={`p-5 rounded-3xl border-2 transition-all font-bold ${category === 'suspect' ? 'border-red-500 bg-red-500/5 text-red-500' : 'border-white/5 bg-white/5 text-gray-600'}`}
                                        >
                                            SUSPECT
                                        </button>
                                        <button
                                            onClick={() => setCategory('vip')}
                                            className={`p-5 rounded-3xl border-2 transition-all font-bold ${category === 'vip' ? 'border-green-500 bg-green-500/5 text-green-500' : 'border-white/5 bg-white/5 text-gray-600'}`}
                                        >
                                            VIP
                                        </button>
                                    </div>
                                </div>
                                <button onClick={handleCreateProfile} className="btn-primary w-full py-5 text-lg uppercase tracking-widest mt-4">CONTINUE BIO-SCAN</button>
                            </motion.div>
                        ) : (
                            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex-1 flex flex-col">
                                <div className="grid grid-cols-3 gap-3 mb-8">
                                    {capturedImages.map((img, i) => (
                                        <div key={i} className="aspect-square rounded-2xl overflow-hidden border border-white/10 relative">
                                            <img src={img} className="w-full h-full object-cover" />
                                            <div className="absolute top-1 right-1 bg-green-500 text-black rounded-full p-0.5"><CheckCircle2 size={10} /></div>
                                        </div>
                                    ))}
                                    <label className="aspect-square rounded-2xl border-2 border-dashed border-white/10 flex flex-col items-center justify-center active:bg-white/5">
                                        <Camera className="text-gray-600 mb-1" size={24} />
                                        <span className="text-[8px] font-bold text-gray-600 uppercase">Capture</span>
                                        <input type="file" capture="user" accept="image/*" multiple onChange={handleFileUpload} className="hidden" />
                                    </label>
                                </div>
                                <div className="glass rounded-[2rem] p-6 mb-8 flex items-center space-x-4">
                                    <div className={`w-3 h-3 rounded-full ${capturedImages.length >= 5 ? 'bg-green-500 animate-pulse border-4 border-green-500/20' : 'bg-red-500'}`}></div>
                                    <p className="text-xs font-bold text-gray-400">
                                        {capturedImages.length >= 5 ? 'BIOMETRIC QUOTA REACHED' : `${capturedImages.length} OF 5 SIGNATURES MINIMUM`}
                                    </p>
                                </div>
                                <div className="mt-auto space-y-4">
                                    <button
                                        onClick={handleRegister}
                                        disabled={capturedImages.length < 5 || registering}
                                        className="btn-primary w-full py-5 text-lg uppercase tracking-widest flex items-center justify-center disabled:grayscale disabled:opacity-20"
                                    >
                                        {registering ? <Loader2 className="animate-spin" /> : 'REGISTER SUBJECT'}
                                    </button>
                                    <button onClick={() => setStep(1)} className="w-full text-center py-4 text-gray-500 font-bold uppercase text-[10px] tracking-widest">BACK TO INFO</button>
                                </div>
                            </motion.div>
                        )}
                    </div>
                )}
            </AnimatePresence>
        </div>
    );
};

export default Registration;
