'use client';

import React, { useEffect, useState } from 'react';
import dynamic from 'next/dynamic';
import { Satellite, ChevronRight, Layers, Eye, ShieldAlert } from 'lucide-react';
import Link from 'next/link';
import { useWorkspaceStore } from '../../../../store/workspaceStore';
import { useProjectStore } from '../../../../store/projectStore';
import { useLayerStore } from '../../../../store/layerStore';

// We just reuse MapCanvas for now
const MapCanvas = dynamic(() => import('../engineering-workspace/components/MapCanvas'), { ssr: false });

export default function SatelliteMonitor() {
  const loadProjects = useProjectStore(s => s.loadProjects);
  const activeProjectId = useProjectStore(s => s.activeProjectId);
  const loadLayers = useLayerStore(s => s.loadLayers);
  const loadAssets = useWorkspaceStore(s => s.loadAssets);
  const setEditingState = useWorkspaceStore(s => s.setEditingState);

  const [activeSatellite, setActiveSatellite] = useState<'sentinel' | 'landsat' | 'planet'>('sentinel');

  useEffect(() => {
    loadProjects();
    setEditingState('idle'); // Ensure no editing tools active
  }, [loadProjects, setEditingState]);

  useEffect(() => {
    if (activeProjectId) {
      loadLayers(activeProjectId);
      loadAssets(activeProjectId);
    }
  }, [activeProjectId, loadLayers, loadAssets]);

  return (
    <div className="flex flex-col h-[calc(100vh-80px)] w-full bg-slate-950 text-slate-200 overflow-hidden" dir="rtl">
      
      {/* Top Header */}
      <div className="h-16 border-b border-slate-800 bg-slate-900/50 backdrop-blur-md flex items-center px-6 justify-between shrink-0 z-10">
        <div className="flex items-center gap-4">
          <Link href="/dashboard/gis-sovereignty" className="p-2 hover:bg-slate-800 rounded-lg transition-colors text-slate-400 hover:text-white">
            <ChevronRight className="w-5 h-5" />
          </Link>
          <div className="h-8 w-1 bg-amber-500 rounded-full"></div>
          <div>
            <h1 className="text-xl font-bold font-mono text-white flex items-center gap-2">
              <Satellite className="w-5 h-5 text-amber-400" />
              مراقبة الأقمار الصناعية
            </h1>
            <p className="text-xs text-slate-400">تحليل التغير البيئي وتغطية الأقمار الصناعية</p>
          </div>
        </div>
      </div>

      <div className="flex flex-1 overflow-hidden relative">
        
        {/* Map Canvas goes under */}
        <main className="flex-1 relative bg-slate-950 z-0">
          <MapCanvas isMonitoringMode={true} />

          {/* Floating UI over the map canvas */}
          <div className="absolute top-4 left-4 w-72 bg-slate-900/90 backdrop-blur-md p-4 rounded-xl border border-slate-700 shadow-2xl z-10">
             <h3 className="text-sm font-bold text-slate-200 mb-4 flex items-center gap-2">
                <Layers className="w-4 h-4 text-amber-400" />
                تحكم التدفق الفضائي 
             </h3>
             <div className="flex flex-col gap-3">
                 <button 
                  onClick={() => setActiveSatellite('sentinel')}
                  className={`flex items-center justify-between p-3 rounded-lg border transition-colors ${activeSatellite === 'sentinel' ? 'bg-amber-900/30 border-amber-500/50 text-amber-300' : 'bg-slate-950/50 border-slate-800 text-slate-400 hover:border-slate-600'}`}>
                    <div className="flex flex-col items-start">
                        <span className="text-xs font-bold font-mono">Sentinel-2 (ESA)</span>
                        <span className="text-[10px] opacity-70">10m Resolution, Multispectral</span>
                    </div>
                    {activeSatellite === 'sentinel' && <Eye className="w-4 h-4" />}
                 </button>

                 <button 
                  onClick={() => setActiveSatellite('landsat')}
                  className={`flex items-center justify-between p-3 rounded-lg border transition-colors ${activeSatellite === 'landsat' ? 'bg-amber-900/30 border-amber-500/50 text-amber-300' : 'bg-slate-950/50 border-slate-800 text-slate-400 hover:border-slate-600'}`}>
                    <div className="flex flex-col items-start">
                        <span className="text-xs font-bold font-mono">Landsat-8 (NASA)</span>
                        <span className="text-[10px] opacity-70">30m Resolution, Thermal</span>
                    </div>
                    {activeSatellite === 'landsat' && <Eye className="w-4 h-4" />}
                 </button>

                 <button 
                  onClick={() => setActiveSatellite('planet')}
                  className={`flex items-center justify-between p-3 rounded-lg border transition-colors ${activeSatellite === 'planet' ? 'bg-amber-900/30 border-amber-500/50 text-amber-300' : 'bg-slate-950/50 border-slate-800 text-slate-400 hover:border-slate-600'}`}>
                    <div className="flex flex-col items-start">
                        <span className="text-xs font-bold font-mono">PlanetScope</span>
                        <span className="text-[10px] opacity-70">3m Resolution, Daily</span>
                    </div>
                    {activeSatellite === 'planet' && <Eye className="w-4 h-4" />}
                 </button>
             </div>

             <div className="mt-6 pt-4 border-t border-slate-800">
                 <label className="flex flex-col gap-2 cursor-pointer">
                    <span className="text-xs text-slate-400 flex items-center gap-2">
                        <ShieldAlert className="w-3 h-3" />
                        المقارنة الزمنية (Temporal Compare)
                    </span>
                    <input type="range" min="0" max="100" defaultValue="50" className="w-full accent-amber-500" />
                    <div className="flex justify-between text-[10px] text-slate-500 mt-1">
                        <span>قبل 6 أشهر</span>
                        <span>اليوم</span>
                    </div>
                 </label>
             </div>
          </div>
        </main>
      </div>

    </div>
  );
}
