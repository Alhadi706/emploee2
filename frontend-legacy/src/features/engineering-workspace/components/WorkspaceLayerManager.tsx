import React, { useState } from 'react';
import { Layers, Plus, Eye, EyeOff, Folder, Hexagon, Route, Wifi, Database } from 'lucide-react';

export default function WorkspaceLayerManager() {
  const [layers, setLayers] = useState([
    { id: '1', name: 'Pipelines', type: 'line', active: true, color: 'text-cyan-400' },
    { id: '2', name: 'Pump Stations', type: 'point', active: true, color: 'text-blue-500' },
    { id: '3', name: 'Sensors', type: 'point', active: true, color: 'text-purple-400' },
    { id: '4', name: 'Zones', type: 'polygon', active: false, color: 'text-emerald-400' },
    { id: '5', name: 'Water infrastructure', type: 'group', active: true, color: 'text-slate-400' },
    { id: '6', name: 'Electrical infrastructure', type: 'group', active: false, color: 'text-yellow-500' }
  ]);
  
  const [activeLayerId, setActiveLayerId] = useState('1');

  const toggleLayer = (id: string) => {
    setLayers(layers.map(l => l.id === id ? { ...l, active: !l.active } : l));
  };

  const getIcon = (type: string, color: string) => {
    switch (type) {
      case 'line': return <Route className={`w-3.5 h-3.5 ${color}`} />;
      case 'point': return <Database className={`w-3.5 h-3.5 ${color}`} />;
      case 'polygon': return <Hexagon className={`w-3.5 h-3.5 ${color}`} />;
      case 'group': return <Folder className={`w-3.5 h-3.5 ${color}`} />;
      default: return <Layers className={`w-3.5 h-3.5 ${color}`} />;
    }
  };

  return (
    <aside className="w-72 border-r rtl:border-l rtl:border-r-0 border-slate-800 bg-slate-900/90 backdrop-blur shrink-0 flex flex-col h-full z-10 shadow-xl shadow-black/50">
      <div className="p-3 border-b flex items-center justify-between border-slate-800 bg-slate-950/50">
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-cyan-500" />
          <h2 className="text-xs font-bold text-white uppercase tracking-widest">Engineering Layers</h2>
        </div>
        <button className="p-1 hover:bg-slate-800 rounded text-slate-400 hover:text-cyan-400 transition-colors" title="Create New Layer">
          <Plus className="w-4 h-4" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-2 scrollbar-thin scrollbar-thumb-slate-700">
        <div className="space-y-1">
          {layers.map((layer) => (
            <div 
              key={layer.id}
              onClick={() => setActiveLayerId(layer.id)}
              className={`flex items-center justify-between p-2 rounded cursor-pointer transition-colors text-sm
                ${activeLayerId === layer.id ? 'bg-slate-800 border border-slate-700' : 'hover:bg-slate-800/50 border border-transparent'}`}
            >
              <div className="flex items-center gap-2">
                {getIcon(layer.type, layer.color)}
                <span className={layer.active ? 'text-slate-200' : 'text-slate-500 line-through decoration-slate-700'}>
                  {layer.name}
                </span>
              </div>
              
              <button 
                onClick={(e) => { e.stopPropagation(); toggleLayer(layer.id); }}
                className="text-slate-500 hover:text-cyan-400 transition-colors"
              >
                {layer.active ? <Eye className="w-4 h-4" /> : <EyeOff className="w-4 h-4" />}
              </button>
            </div>
          ))}
        </div>
      </div>
    </aside>
  );
}
