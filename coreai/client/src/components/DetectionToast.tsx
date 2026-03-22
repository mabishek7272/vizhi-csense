import React, { useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { AlertTriangle, X } from 'lucide-react';

interface ToastProps {
    isVisible: boolean;
    onClose: () => void;
    data: {
        suspectName: string;
        confidence: number;
        camera: string;
        timestamp: string;
    } | null;
}

const DetectionToast: React.FC<ToastProps> = ({ isVisible, onClose, data }) => {
    useEffect(() => {
        if (isVisible) {
            const timer = setTimeout(() => {
                onClose();
            }, 5000);
            return () => clearTimeout(timer);
        }
    }, [isVisible, onClose]);

    return (
        <AnimatePresence>
            {isVisible && data && (
                <motion.div
                    initial={{ x: 400, opacity: 0 }}
                    animate={{ x: 0, opacity: 1 }}
                    exit={{ x: 400, opacity: 0 }}
                    transition={{ type: "spring", stiffness: 300, damping: 30 }}
                    className="fixed top-24 right-6 z-50 pointer-events-auto"
                >
                    <div className="glass-panel p-4 rounded-xl border-l-4 border-red-500 shadow-2xl shadow-red-900/30 w-80 relative overflow-hidden group">
                        <div className="absolute inset-0 bg-red-500/5 animate-pulse"></div>

                        <button
                            onClick={onClose}
                            className="absolute top-2 right-2 text-gray-400 hover:text-white transition-colors"
                        >
                            <X size={14} />
                        </button>

                        <div className="flex items-start space-x-3 relative z-10">
                            <div className="p-2 bg-red-500/20 rounded-lg text-red-500 animate-bounce">
                                <AlertTriangle size={20} />
                            </div>
                            <div>
                                <h4 className="font-bold text-white text-sm uppercase tracking-wide">Threat Detected</h4>
                                <p className="text-xl font-display font-bold text-red-400 mt-1">{data.suspectName}</p>
                                <div className="flex items-center space-x-3 mt-2 text-xs text-gray-400">
                                    <span className="bg-white/10 px-2 py-0.5 rounded capitalize">{data.camera}</span>
                                    <span className="text-gold-500 font-mono">{(data.confidence * 100).toFixed(1)}% Match</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
};

export default DetectionToast;
