import React from 'react';
import { Target, Maximize, Orbit } from 'lucide-react';

export default function BottomPanel() {
  return (
    <div className="h-8 bg-slate-950 border-t border-slate-800 flex items-center justify-between px-4 text-xs text-slate-500 z-10 shrink-0">
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-2">
          <Target size={14} className="text-slate-400" />
          <span>Lat: 32.8872, Lng: 13.1913</span>
        </div>
        <div className="flex items-center gap-2">
          <Orbit size={14} className="text-slate-400" />
          <span>Zoom: 15.4</span>
        </div>
        <div className="flex items-center gap-2">
          <Maximize size={14} className="text-slate-400" />
          <span>Scale: 1:2500</span>
        </div>
      </div>

      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></div>
          <span>متصل بمحرك OpenLayers</span>
        </div>
        <span>EPSG:3857</span>
      </div>
    </div>
  );
}
