import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Shield, PlayCircle, Key } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../../stores/authStore';

export default function SovereignGateway() {
  const [isLoggingIn, setIsLoggingIn] = useState(false);
  const navigate = useNavigate();
  const { login } = useAuthStore();

  const handleLogin = () => {
    setIsLoggingIn(true);
    setTimeout(() => {
      login();
      navigate('/hub');
    }, 1500);
  };

  const handleDemo = () => {
    login();
    navigate('/projects/1/workspace');
  };

  return (
    <div className="relative w-screen h-screen overflow-hidden bg-slate-950 text-slate-200 font-sans">
      <motion.div
        className="absolute inset-0 z-0 origin-center"
        initial={{ scale: 1, opacity: 1 }}
        animate={isLoggingIn ? { scale: 15, opacity: 0 } : { scale: 1, opacity: 1 }}
        transition={{ duration: 1.5, ease: "easeInOut" }}
        style={{
          backgroundImage: `linear-gradient(to right, rgba(30, 41, 59, 0.2) 1px, transparent 1px), linear-gradient(to bottom, rgba(30, 41, 59, 0.2) 1px, transparent 1px)`,
          backgroundSize: '40px 40px',
        }}
      >
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_center,_transparent_0%,_#020617_100%)]" />
      </motion.div>

      <AnimatePresence>
        <motion.div
          className="relative z-10 flex flex-col items-center justify-center w-full h-full"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: isLoggingIn ? 0 : 1, y: isLoggingIn ? -50 : 0 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.5 }}
        >
          <div className="mb-12 text-center">
            <Shield className="w-16 h-16 mx-auto mb-4 text-cyan-500" />
            <h1 className="text-3xl font-light tracking-widest text-white uppercase">Sovereign Spatial ERP</h1>
            <p className="mt-2 text-sm tracking-widest text-cyan-500/70">National Resource Intelligence</p>
          </div>

          <div className="p-8 border rounded-xl bg-slate-900/40 backdrop-blur-md border-slate-700/50 w-96 shadow-[0_0_50px_rgba(6,182,212,0.1)]">
            <div className="space-y-4">
              <button
                onClick={handleLogin}
                className="flex items-center justify-between w-full p-4 transition-all border rounded-lg group bg-slate-800/50 border-cyan-900/50 hover:border-cyan-500/50 hover:bg-cyan-950/30"
              >
                <div className="flex items-center gap-3">
                  <Key className="w-5 h-5 text-cyan-500" />
                  <span className="text-sm font-medium tracking-wide">Organization Login</span>
                </div>
                <div className="w-2 h-2 rounded-full bg-cyan-500 group-hover:animate-pulse"></div>
              </button>

              <button 
                onClick={handleDemo}
                className="flex items-center w-full gap-3 p-4 transition-all border rounded-lg bg-slate-800/30 border-slate-800 hover:border-slate-600 hover:bg-slate-800/50"
              >
                <PlayCircle className="w-5 h-5 text-slate-400" />
                <span className="text-sm text-slate-300">Interactive Demo (Workspace)</span>
              </button>

              <div className="pt-4 mt-6 text-center border-t border-slate-800/50">
                <a href="#" className="text-xs text-slate-500 hover:text-cyan-400">Request Integration Access</a>
              </div>
            </div>
          </div>
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
