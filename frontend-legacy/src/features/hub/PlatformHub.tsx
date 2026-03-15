import React from 'react';
import { motion } from 'framer-motion';
import { Globe, Building2, Map, Shield } from 'lucide-react';

export default function PlatformHub() {
  const authorities = [
    { name: "Great Man Made River Authority", projects: 4, icon: <Map className="w-6 h-6 text-cyan-500" /> },
    { name: "National Oil Corporation", projects: 12, icon: <Building2 className="w-6 h-6 text-orange-500" /> },
    { name: "General Electricity Company", projects: 8, icon: <Shield className="w-6 h-6 text-yellow-500" /> },
  ];

  return (
    <div className="min-h-screen bg-slate-950 text-slate-200 p-8">
      <header className="mb-12 border-b border-slate-800 pb-6 flex justify-between items-end">
        <div>
          <h1 className="text-3xl font-light tracking-wider text-white">INFRASTRUCTURE HUB</h1>
          <p className="text-slate-400 mt-2">Select an authority or mega-project to enter the Command Center.</p>
        </div>
        <div className="text-right">
          <div className="text-sm font-semibold text-cyan-500">STATE OF LIBYA</div>
          <div className="text-xs text-slate-500">Sovereign Spatial ERP</div>
        </div>
      </header>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {authorities.map((auth, index) => (
          <motion.div 
            key={index}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.1 }}
            className="bg-slate-900 border border-slate-800 rounded-xl p-6 hover:border-cyan-500 hover:shadow-[0_0_30px_rgba(6,182,212,0.15)] cursor-pointer transition-all group"
          >
            <div className="flex items-start justify-between mb-4">
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 group-hover:border-cyan-900">
                {auth.icon}
              </div>
              <span className="text-xs font-medium px-2 py-1 bg-slate-800 rounded-full text-slate-300 group-hover:bg-cyan-950 group-hover:text-cyan-400 border border-slate-700">
                {auth.projects} Mega Projects
              </span>
            </div>
            <h2 className="text-lg font-semibold text-white mb-2">{auth.name}</h2>
            <p className="text-sm text-slate-400 mb-6 line-clamp-2">
              Manage operational layers, water quality systems, and spatial intelligence resources across all distributed systems.
            </p>
            <div className="flex items-center text-sm font-medium text-cyan-500 opacity-0 group-hover:opacity-100 transition-opacity translate-x-[-10px] group-hover:translate-x-0 transform duration-300">
              Enter Command Center <ArrowRightIcon className="w-4 h-4 ml-2" />
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  );
}

function ArrowRightIcon(props: any) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <line x1="5" y1="12" x2="19" y2="12"></line>
      <polyline points="12 5 19 12 12 19"></polyline>
    </svg>
  );
}