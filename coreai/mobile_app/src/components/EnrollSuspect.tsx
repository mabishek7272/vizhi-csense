import { useState } from 'react';
import { Camera, CheckCircle, Image as ImageIcon } from 'lucide-react';
import axios from 'axios';
import '../mobile.css';

interface EnrollProps {
    apiUrl: string;
    onSuccess: () => void;
}

export default function EnrollSuspect({ apiUrl, onSuccess }: EnrollProps) {
    const [name, setName] = useState('');
    const [type, setType] = useState<'Suspect' | 'VIP'>('Suspect');
    const [images, setImages] = useState<Blob[]>([]);
    const [step, setStep] = useState(1);
    const [loading, setLoading] = useState(false);
    const [progress, setProgress] = useState(0);

    const handleImageCapture = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files[0]) {
            setImages([...images, e.target.files[0]]);
        }
    };

    const handleSubmit = async () => {
        if (!name || images.length < 1) return;
        setLoading(true);
        setProgress(0);

        try {
            // 1. Create Profile
            const createForm = new FormData();
            createForm.append('suspect_name', name);
            createForm.append('type', type);

            await axios.post(`${apiUrl}/create-suspect`, createForm);

            // 2. Upload Images
            const total = images.length;
            for (let i = 0; i < total; i++) {
                const imgForm = new FormData();
                imgForm.append('file', images[i], `capture_${i}.jpg`);
                imgForm.append('angle', `view_${i}`);

                await axios.post(`${apiUrl}/upload-suspect-image/${name}`, imgForm);

                // Update Progress
                setProgress(Math.round(((i + 1) / total) * 100));
            }

            // 3. Trigger Enrollment
            await axios.post(`${apiUrl}/enroll-suspects`, {});

            setLoading(false);
            onSuccess();
        } catch (err: any) {
            console.error(err);
            setLoading(false);
            const msg = err.response?.data?.message || err.message;
            alert("Enrollment Failed: " + msg);
        }
    };

    return (
        <div className="app-container">
            {/* Steps Header */}
            <div className="enroll-steps">
                <div className={`step-indicator ${step >= 1 ? 'active' : ''}`} />
                <div className={`step-indicator ${step >= 2 ? 'active' : ''}`} />
                <div className={`step-indicator ${step >= 3 ? 'active' : ''}`} />
            </div>

            <h2 className="brand-title mb-6 text-xl">New Target Profile</h2>

            {/* STEP 1: DETAILS */}
            {step === 1 && (
                <div className="animate-in slide-in-from-right fade-in text-left">
                    <div className="input-group">
                        <label className="input-label">Target Name / ID</label>
                        <input
                            value={name}
                            onChange={(e) => setName(e.target.value)}
                            className="auth-input"
                            placeholder="Type Name Here..."
                        />
                    </div>

                    <label className="input-label mb-2 block">Classification</label>
                    <div className="toggle-group">
                        <button
                            onClick={() => setType('Suspect')}
                            className={`toggle-btn ${type === 'Suspect' ? 'active' : ''}`}
                        >
                            SUSPECT
                        </button>
                        <button
                            onClick={() => setType('VIP')}
                            className={`toggle-btn ${type === 'VIP' ? 'active' : ''}`}
                        >
                            VIP
                        </button>
                    </div>

                    <button
                        onClick={() => setStep(2)}
                        disabled={!name}
                        className="action-btn"
                    >
                        Next Step
                    </button>
                </div>
            )}

            {/* STEP 2: CAPTURE PHOTOS */}
            {step === 2 && (
                <div className="animate-in slide-in-from-right fade-in text-left">
                    <div className="text-center mb-6">
                        <div className="text-4xl font-bold text-gold mb-1">{images.length} / 5</div>
                        <p className="text-sm text-gray-400 uppercase font-bold">Multi-Angle Coverage</p>
                    </div>

                    <div className="grid grid-cols-2 gap-2 mb-6">
                        {[...Array(5)].map((_, i) => (
                            <div key={i} className="aspect-square bg-[#1a1a1a] border border-gray-700 rounded-lg overflow-hidden flex items-center justify-center relative">
                                {images[i] ? (
                                    <img src={URL.createObjectURL(images[i])} className="w-full h-full object-cover" />
                                ) : (
                                    <span className="text-gray-600 text-xs font-mono">SLOT {i + 1}</span>
                                )}
                            </div>
                        ))}
                    </div>

                    {images.length < 5 && (
                        <div className="flex gap-2 mb-4">
                            {/* CAMERA BUTTON */}
                            <div className="relative flex-1">
                                <input
                                    type="file"
                                    accept="image/*"
                                    capture="environment" // Forces Camera
                                    onChange={handleImageCapture}
                                    className="absolute inset-0 w-full h-full opacity-0 z-10"
                                />
                                <button className="action-btn bg-[#222] border border-white/20 text-white w-full flex items-center justify-center gap-2">
                                    <Camera size={20} /> Camera
                                </button>
                            </div>

                            {/* GALLERY BUTTON */}
                            <div className="relative flex-1">
                                <input
                                    type="file"
                                    accept="image/*"
                                    // No capture attribute = Options/Gallery
                                    onChange={handleImageCapture}
                                    className="absolute inset-0 w-full h-full opacity-0 z-10"
                                />
                                <button className="action-btn bg-[#222] border border-white/20 text-white w-full flex items-center justify-center gap-2">
                                    <ImageIcon size={20} /> Gallery
                                </button>
                            </div>
                        </div>
                    )}

                    {images.length >= 5 && (
                        <button onClick={() => setStep(3)} className="action-btn">
                            Review & Enroll
                        </button>
                    )}
                </div>
            )}

            {/* STEP 3: SUBMIT */}
            {step === 3 && (
                <div className="flex flex-col items-center justify-center h-[50vh] animate-in slide-in-from-right fade-in px-4">
                    <CheckCircle size={64} className="text-gold mb-6" />
                    <h3 className="text-white text-xl font-bold uppercase mb-2">Ready to Enroll</h3>

                    {loading ? (
                        <div className="w-full mt-4">
                            <p className="text-gray-400 text-center text-sm mb-2 font-mono">
                                UPLOADING TO SERVER: {progress}%
                            </p>
                            <div className="w-full bg-[#333] rounded-full h-6 overflow-hidden border border-[#555]">
                                <div
                                    className="bg-gold h-full transition-all duration-300 ease-out flex items-center justify-center text-[10px] text-black font-bold"
                                    style={{ width: `${progress}%` }}
                                >
                                    {progress > 5 && `${progress}%`}
                                </div>
                            </div>
                        </div>
                    ) : (
                        <>
                            <p className="text-gray-400 text-center text-sm w-2/3 mb-8">
                                Confirming 5 HD images for profile "{name}".
                            </p>
                            <button onClick={handleSubmit} className="action-btn">
                                CONFIRM ENROLLMENT
                            </button>
                        </>
                    )}
                </div>
            )}
        </div>
    );
}
