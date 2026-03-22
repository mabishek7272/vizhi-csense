import React, { useState, useEffect } from 'react';
import {
    Users,
    UserPlus,
    Upload,
    Trash2,
    CheckCircle,
    X,
    ChevronRight,
    ChevronLeft,
    ShieldCheck,
    AlertCircle,
    Loader2,
    Shield
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import api from '../services/api';

interface Suspect {
    id: number;
    name: string;
    category: 'suspect' | 'vip';
    image_count: number;
    enrolled: boolean;
    created_at: string;
}

const MIN_REQUIRED_IMAGES = 5;

const Suspects = () => {
    const [suspects, setSuspects] = useState<Suspect[]>([]);
    const [loading, setLoading] = useState(true);
    const [showAddModal, setShowAddModal] = useState(false);
    const [enrollStep, setEnrollStep] = useState(1);

    // Form State
    const [formData, setFormData] = useState({
        name: '',
        category: 'suspect' as 'suspect' | 'vip',
        notes: ''
    });

    // Upload State
    const [uploadedFiles, setUploadedFiles] = useState<{ file: File, validated: boolean, error?: string }[]>([]);
    const [validating, setValidating] = useState(false);
    const [finalizing, setFinalizing] = useState(false);
    const [createdSuspectId, setCreatedSuspectId] = useState<number | null>(null);

    useEffect(() => {
        fetchSuspects();
    }, []);

    const fetchSuspects = async () => {
        try {
            const response = await api.get('/suspects');
            // Backend returns data: { success: true, data: [...] }
            setSuspects(response.data.data || []);
        } catch (error) {
            console.error('Error fetching suspects:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleNextStep = async () => {
        if (enrollStep === 1) {
            if (!formData.name) {
                alert("Please enter a name");
                return;
            }
            try {
                const fData = new FormData();
                fData.append('name', formData.name);
                fData.append('category', formData.category);
                fData.append('notes', formData.notes);

                const res = await api.post('/suspects', fData);
                setCreatedSuspectId(res.data.id);
                setEnrollStep(2);
            } catch (error: any) {
                alert(error.response?.data?.message || "Failed to create profile");
            }
        }
    };

    const validateAndAddFile = async (file: File) => {
        setValidating(true);
        const fData = new FormData();
        fData.append('file', file);

        try {
            const res = await api.post('/validate-face', fData);
            if (res.data.success) {
                setUploadedFiles(prev => [...prev, { file, validated: true }]);
            }
        } catch (error: any) {
            const msg = error.response?.data?.message || "Validation failed";
            setUploadedFiles(prev => [...prev, { file, validated: false, error: msg }]);
        } finally {
            setValidating(false);
        }
    };

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files) {
            Array.from(e.target.files).forEach(file => {
                validateAndAddFile(file);
            });
        }
    };

    const removeFile = (index: number) => {
        setUploadedFiles(prev => prev.filter((_, i) => i !== index));
    };

    const handleCompleteEnrollment = async () => {
        if (uploadedFiles.filter(f => f.validated).length < MIN_REQUIRED_IMAGES) {
            alert(`Please upload at least ${MIN_REQUIRED_IMAGES} valid face images.`);
            return;
        }

        setFinalizing(true);
        try {
            // 1. Upload all validated images
            for (const item of uploadedFiles) {
                if (item.validated) {
                    const fData = new FormData();
                    fData.append('file', item.file);
                    await api.post(`/suspects/${createdSuspectId}/images`, fData);
                }
            }

            // 2. Trigger enrollment (vector generation)
            await api.post('/enroll');

            alert("Enrollment Successful! Vectors generated for AI recognition.");
            setShowAddModal(false);
            resetWizard();
            fetchSuspects();
        } catch (error) {
            console.error("Enrollment failed", error);
            alert("An error occurred during finalization.");
        } finally {
            setFinalizing(false);
        }
    };

    const resetWizard = () => {
        setEnrollStep(1);
        setFormData({ name: '', category: 'suspect', notes: '' });
        setUploadedFiles([]);
        setCreatedSuspectId(null);
    };

    const handleDelete = async (id: number) => {
        if (!window.confirm('Delete this profile and all associated data?')) return;
        try {
            await api.delete(`/suspects/${id}`);
            fetchSuspects();
        } catch (error) {
            console.error('Error deleting suspect:', error);
        }
    };

    const handleEnrollAll = async () => {
        try {
            setLoading(true);
            const response = await api.post('/enroll');
            alert(response.data.message);
            fetchSuspects();
        } catch (error: any) {
            alert('Enrollment failed: ' + (error.response?.data?.message || error.message));
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="space-y-8 p-6 lg:p-10">
            {/* Header */}
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
                <div>
                    <h2 className="text-4xl font-display font-bold text-white mb-2 tracking-tight">Identity Database</h2>
                    <p className="text-gray-400 text-lg">Manage suspect profiles and VIP status for live recognition</p>
                </div>
                <div className="flex items-center space-x-4">
                    <button
                        onClick={handleEnrollAll}
                        className="px-6 py-3 bg-obsidian-800 border border-white/10 text-gray-300 rounded-2xl hover:bg-white/5 transition-all flex items-center group"
                    >
                        <ShieldCheck size={20} className="mr-2 group-hover:text-gold-500 transition-colors" />
                        Reprocess All
                    </button>
                    <button
                        onClick={() => setShowAddModal(true)}
                        className="px-6 py-3 bg-gold-600 text-black font-bold rounded-2xl hover:bg-gold-500 transition-all flex items-center shadow-2xl shadow-gold-500/20 active:scale-95"
                    >
                        <UserPlus size={20} className="mr-2" />
                        Create Profile
                    </button>
                </div>
            </div>

            {/* Suspect Grid */}
            {loading ? (
                <div className="flex items-center justify-center py-20">
                    <Loader2 size={40} className="text-gold-500 animate-spin" />
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-8">
                    {suspects.map((suspect) => (
                        <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            key={suspect.id}
                            className="bg-obsidian-900/40 border border-white/5 rounded-[2rem] p-8 hover:border-white/20 transition-all group relative overflow-hidden backdrop-blur-xl"
                        >
                            <div className="flex items-start justify-between mb-6">
                                <div className={`w-16 h-16 rounded-full flex items-center justify-center text-xl font-bold border-2 ${suspect.category === 'vip' ? 'bg-green-500/10 border-green-500/30 text-green-500' : 'bg-gold-500/10 border-gold-500/30 text-gold-500'
                                    }`}>
                                    {suspect.name.substring(0, 2).toUpperCase()}
                                </div>
                                <div className="flex space-x-2">
                                    <div className={`px-3 py-1 rounded-full text-[10px] font-bold uppercase tracking-widest border ${suspect.category === 'vip' ? 'bg-green-500/20 border-green-500/30 text-green-400' : 'bg-red-500/20 border-red-500/30 text-red-500'
                                        }`}>
                                        {suspect.category}
                                    </div>
                                    <button
                                        onClick={() => handleDelete(suspect.id)}
                                        className="p-2 text-gray-500 hover:text-red-500 transition-colors rounded-xl hover:bg-red-500/10 opacity-0 group-hover:opacity-100"
                                    >
                                        <Trash2 size={18} />
                                    </button>
                                </div>
                            </div>

                            <h3 className="text-2xl font-bold text-white mb-2">{suspect.name}</h3>
                            <div className="flex items-center text-gray-400 text-sm space-x-3 mb-6">
                                <span className="flex items-center">
                                    <Shield size={14} className="mr-1 text-gold-500" />
                                    {suspect.image_count} Signatures
                                </span>
                                <span className={`flex items-center ${suspect.enrolled ? 'text-green-400' : 'text-yellow-400'}`}>
                                    <CheckCircle size={14} className="mr-1" />
                                    {suspect.enrolled ? 'Active' : 'Pending'}
                                </span>
                            </div>

                            <div className="h-1 w-full bg-white/5 rounded-full overflow-hidden">
                                <div className={`h-full transition-all duration-1000 ${suspect.enrolled ? 'bg-green-500 w-full' : 'bg-yellow-500 w-1/3 pulse'}`}></div>
                            </div>

                            {/* Ambient Glow */}
                            <div className={`absolute -bottom-10 -right-10 w-24 h-24 blur-[60px] rounded-full pointer-events-none ${suspect.category === 'vip' ? 'bg-green-500/20' : 'bg-gold-500/20'
                                }`}></div>
                        </motion.div>
                    ))}
                </div>
            )}

            {/* Enrollment Wizard Modal */}
            <AnimatePresence>
                {showAddModal && (
                    <div className="fixed inset-0 bg-black/90 backdrop-blur-xl z-[150] flex items-center justify-center p-4">
                        <motion.div
                            initial={{ scale: 0.95, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            exit={{ scale: 0.95, opacity: 0 }}
                            className="bg-obsidian-900 border border-white/10 rounded-[2.5rem] p-10 max-w-2xl w-full relative shadow-[0_0_100px_rgba(0,0,0,0.8)]"
                        >
                            <button
                                onClick={() => { setShowAddModal(false); resetWizard(); }}
                                className="absolute top-6 right-6 p-2 text-gray-500 hover:text-white transition-colors"
                            >
                                <X size={24} />
                            </button>

                            {/* Steps Indicator */}
                            <div className="flex items-center justify-center space-x-4 mb-10">
                                {[1, 2, 3].map(s => (
                                    <div key={s} className="flex items-center">
                                        <div className={`w-10 h-10 rounded-full flex items-center justify-center font-bold transition-all ${enrollStep >= s ? 'bg-gold-500 text-black' : 'bg-white/10 text-gray-500'
                                            }`}>
                                            {s}
                                        </div>
                                        {s < 3 && <div className={`w-12 h-0.5 mx-2 ${enrollStep > s ? 'bg-gold-500' : 'bg-white/10'}`}></div>}
                                    </div>
                                ))}
                            </div>

                            {enrollStep === 1 && (
                                <motion.div initial={{ x: 20, opacity: 0 }} animate={{ x: 0, opacity: 1 }}>
                                    <h3 className="text-3xl font-bold text-white mb-2">Subject Information</h3>
                                    <p className="text-gray-400 mb-8">Establish basic identity and classification</p>

                                    <div className="space-y-6">
                                        <div>
                                            <label className="block text-xs font-bold text-gray-500 uppercase tracking-widest mb-3">Full Legal Name</label>
                                            <input
                                                type="text"
                                                value={formData.name}
                                                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                                                className="w-full bg-black/40 border border-white/10 rounded-2xl px-6 py-4 text-white text-lg focus:border-gold-500/50 outline-none transition-all placeholder:text-white/10"
                                                placeholder="e.g. John Doe"
                                                autoFocus
                                            />
                                        </div>

                                        <div>
                                            <label className="block text-xs font-bold text-gray-500 uppercase tracking-widest mb-3">Classification</label>
                                            <div className="grid grid-cols-2 gap-4">
                                                <button
                                                    onClick={() => setFormData({ ...formData, category: 'suspect' })}
                                                    className={`p-4 rounded-2xl border-2 transition-all flex items-center justify-center space-x-3 ${formData.category === 'suspect'
                                                        ? 'bg-red-500/10 border-red-500 text-red-500'
                                                        : 'bg-white/5 border-transparent text-gray-500 hover:bg-white/10'
                                                        }`}
                                                >
                                                    <AlertCircle size={20} />
                                                    <span className="font-bold">SUSPECT</span>
                                                </button>
                                                <button
                                                    onClick={() => setFormData({ ...formData, category: 'vip' })}
                                                    className={`p-4 rounded-2xl border-2 transition-all flex items-center justify-center space-x-3 ${formData.category === 'vip'
                                                        ? 'bg-green-500/10 border-green-500 text-green-400'
                                                        : 'bg-white/5 border-transparent text-gray-500 hover:bg-white/10'
                                                        }`}
                                                >
                                                    <Users size={20} />
                                                    <span className="font-bold">VIP ENTRY</span>
                                                </button>
                                            </div>
                                        </div>
                                    </div>

                                    <div className="flex justify-end mt-12">
                                        <button
                                            onClick={handleNextStep}
                                            className="px-8 py-4 bg-gold-600 text-black font-bold rounded-2xl hover:bg-gold-500 flex items-center shadow-xl shadow-gold-500/20"
                                        >
                                            Next: Bio-Signatures
                                            <ChevronRight size={20} className="ml-2" />
                                        </button>
                                    </div>
                                </motion.div>
                            )}

                            {enrollStep === 2 && (
                                <motion.div initial={{ x: 20, opacity: 0 }} animate={{ x: 0, opacity: 1 }}>
                                    <h3 className="text-3xl font-bold text-white mb-2">Upload Biometrics</h3>
                                    <p className="text-gray-400 mb-6">Upload 5-6 HD images with clear facial features</p>

                                    <div className="max-h-[420px] overflow-y-auto pr-2" style={{
                                        scrollbarWidth: 'thin',
                                        scrollbarColor: 'rgba(212, 175, 55, 0.5) rgba(255, 255, 255, 0.05)'
                                    }}>
                                        <div className="grid grid-cols-3 gap-4 mb-8">
                                            {uploadedFiles.map((item, i) => (
                                                <div key={i} className="relative aspect-square rounded-2xl overflow-hidden bg-black/40 border border-white/10 group">
                                                    <img
                                                        src={URL.createObjectURL(item.file)}
                                                        className={`w-full h-full object-cover ${!item.validated ? 'opacity-40 grayscale' : ''}`}
                                                        alt="Facial sample"
                                                    />
                                                    <div className="absolute inset-x-0 bottom-0 p-2 bg-black/80 flex items-center justify-between">
                                                        {item.validated ? (
                                                            <ShieldCheck className="text-green-500" size={14} />
                                                        ) : (
                                                            <AlertCircle className="text-red-500" size={14} />
                                                        )}
                                                        <button onClick={() => removeFile(i)} className="text-gray-500 hover:text-red-500 transition-colors">
                                                            <Trash2 size={14} />
                                                        </button>
                                                    </div>
                                                    {!item.validated && (
                                                        <div className="absolute inset-0 flex items-center justify-center p-2 text-center text-[10px] text-red-400 font-bold bg-black/60 opacity-0 group-hover:opacity-100 transition-opacity">
                                                            {item.error || "No Face"}
                                                        </div>
                                                    )}
                                                </div>
                                            ))}
                                            {uploadedFiles.length < 9 && (
                                                <label className={`aspect-square rounded-2xl border-2 border-dashed flex flex-col items-center justify-center transition-all cursor-pointer ${validating ? 'bg-white/5 border-gold-500/20' : 'bg-white/5 border-white/10 hover:bg-white/10 hover:border-white/20'
                                                    }`}>
                                                    {validating ? (
                                                        <Loader2 className="text-gold-500 animate-spin" size={24} />
                                                    ) : (
                                                        <>
                                                            <Upload className="text-gray-500 mb-2" size={24} />
                                                            <span className="text-[10px] font-bold text-gray-500 uppercase tracking-widest text-center px-2">HD Upload</span>
                                                        </>
                                                    )}
                                                    <input type="file" multiple className="hidden" onChange={handleFileChange} accept="image/*" />
                                                </label>
                                            )}
                                        </div>
                                    </div>

                                    <div className="bg-white/5 rounded-2xl p-4 mb-8 flex items-center">
                                        <div className={`w-3 h-3 rounded-full mr-3 ${uploadedFiles.filter(f => f.validated).length >= MIN_REQUIRED_IMAGES ? 'bg-green-500 shadow-[0_0_10px_rgba(34,197,94,0.5)]' : 'bg-red-500'}`}></div>
                                        <span className="text-sm font-bold text-gray-400">
                                            {uploadedFiles.filter(f => f.validated).length} of {MIN_REQUIRED_IMAGES} valid images confirmed
                                        </span>
                                    </div>

                                    <div className="flex justify-between items-center mt-auto">
                                        <button onClick={() => setEnrollStep(1)} className="text-gray-500 font-bold hover:text-white flex items-center">
                                            <ChevronLeft size={20} className="mr-1" /> Back
                                        </button>
                                        <button
                                            onClick={handleCompleteEnrollment}
                                            disabled={uploadedFiles.filter(f => f.validated).length < MIN_REQUIRED_IMAGES || finalizing}
                                            className={`px-10 py-4 bg-gold-600 text-black font-bold rounded-2xl hover:bg-gold-500 flex items-center shadow-xl shadow-gold-500/20 disabled:grayscale disabled:opacity-50 disabled:cursor-not-allowed`}
                                        >
                                            {finalizing ? (
                                                <><Loader2 className="animate-spin mr-2" size={20} /> Finalizing Vectors...</>
                                            ) : (
                                                <>Complete Enrollment</>
                                            )}
                                        </button>
                                    </div>
                                </motion.div>
                            )}
                        </motion.div>
                    </div>
                )}
            </AnimatePresence>

            <style>{`
                .pulse {
                    animation: pulse 2s infinite;
                }
                @keyframes pulse {
                    0% { opacity: 1; }
                    50% { opacity: 0.5; }
                    100% { opacity: 1; }
                }
            `}</style>
        </div>
    );
};

export default Suspects;
