import React from 'react';
import { MousePointer2, AlertCircle, Save } from 'lucide-react';

export default function StatusPanel() {
  return (
    <div className="h-8 border-t border-slate-800 bg-slate-900/90 backdrop-blur z-20 flex items-center justify-between px-4 shrink-0 text-xs text-slate-400">
      
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-1.5">
          <MousePointer2 className="w-3.5 h-3.5 text-cyan-500" />
          <span>Select an element to view properties</span>
        </div>
        
        <div className="w-[1px] h-4 bg-slate-700"></div>
        
        <div className="flex items-center gap-1.5">
          <AlertCircle className="w-3.5 h-3.5 text-orange-400" />
          <span>3 Unsaved local changes</span>
        </div>
      </div>

      <div className="flex flex-row items-center gap-4">
         <span className="font-mono text-slate-500">ZOOM: 6.0</span>
         <span className="font-mono text-slate-500">EPSG:3857</span>
         <span className="font-mono text-slate-500">21.000, 29.000</span>
         
         <button className="flex items-center gap-1.5 bg-slate-800 hover:bg-slate-700 text-white px-2 py-0.5 rounded transition-colors ml-2">
           <Save className="w-3.5 h-3.5" />
           <span>Commit to Main</span>
         </button>
      </div>

    </div>
  );
}
