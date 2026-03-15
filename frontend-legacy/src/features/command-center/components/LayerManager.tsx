import React, { useState } from 'react';
import { Layers, Search, Eye, EyeOff, Zap, Droplet, Wifi, Settings2, ChevronDown, Filter } from 'lucide-react';
import { useTranslation } from 'react-i18next';

type LayerGroup = {
  id: string;
  nameKey: string;
  icon: React.ReactNode;
  layers: { id: string; nameKey: string; active: boolean; color: string }[];
};

export default function LayerManager() {
  const { t } = useTranslation();
  const [groups, setGroups] = useState<LayerGroup[]>([
    {
      id: 'water',
      nameKey: 'layerManager.water',
      icon: <Droplet className="w-4 h-4 text-cyan-500" />,
      layers: [
        { id: 'pipelines', nameKey: 'layerManager.pipelines', active: true, color: 'bg-cyan-500' },
        { id: 'pumps', nameKey: 'layerManager.pumps', active: true, color: 'bg-blue-600' },
        { id: 'wells', nameKey: 'layerManager.wells', active: true, color: 'bg-teal-400' },
      ]
    },
    {
      id: 'electricity',
      nameKey: 'layerManager.electricity',
      icon: <Zap className="w-4 h-4 text-yellow-500" />,
      layers: [
        { id: 'substations', nameKey: 'layerManager.substations', active: false, color: 'bg-yellow-500' },
        { id: 'transmission', nameKey: 'layerManager.transmission', active: false, color: 'bg-orange-400' }
      ]
    },
    {
      id: 'sensors',
      nameKey: 'layerManager.sensors',
      icon: <Wifi className="w-4 h-4 text-purple-500" />,
      layers: [
        { id: 'flow_sensors', nameKey: 'layerManager.flow_sensors', active: true, color: 'bg-purple-500' },
        { id: 'quality_sensors', nameKey: 'layerManager.quality_sensors', active: false, color: 'bg-pink-400' }
      ]
    },
    {
      id: 'satellite',
      nameKey: 'layerManager.satellite',
      icon: <Layers className="w-4 h-4 text-slate-400" />,
      layers: [
        { id: 'sentinel_true', nameKey: 'layerManager.sentinel_true', active: false, color: 'bg-slate-300' },
        { id: 'ndvi', nameKey: 'layerManager.ndvi', active: false, color: 'bg-green-500' }
      ]
    }
  ]);

  const toggleLayer = (groupId: string, layerId: string) => {
    setGroups(groups.map(g => {
      if (g.id === groupId) {
        return {
          ...g,
          layers: g.layers.map(l => l.id === layerId ? { ...l, active: !l.active } : l)
        };
      }
      return g;
    }));
  };

  return (
    <aside className="w-72 bg-slate-900/90 backdrop-blur-md border-r rtl:border-r-0 rtl:border-l border-slate-800 flex flex-col z-30 shrink-0 h-full overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-slate-800">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Layers className="w-5 h-5 text-cyan-500" />
            <h2 className="font-semibold text-sm tracking-wide text-white">{t('layerManager.title')}</h2>
          </div>
          <Filter className="w-4 h-4 text-slate-400 cursor-pointer hover:text-cyan-400" />
        </div>
        
        {/* Layer Search */}
        <div className="relative">
          <Search className="w-3.5 h-3.5 absolute ltr:left-2.5 rtl:right-2.5 top-2 text-slate-500" />
          <input 
            type="text" 
            placeholder={t('layerManager.filter')} 
            className="w-full bg-slate-950 border border-slate-800 rounded ltr:pl-8 rtl:pr-8 py-1.5 text-xs focus:outline-none focus:border-cyan-500 focus:ring-1 focus:ring-cyan-500 text-white placeholder:text-slate-600"
          />
        </div>
      </div>

      {/* Layer Tree */}
      <div className="flex-1 overflow-y-auto p-2 scrollbar-thin scrollbar-thumb-slate-800">
        {groups.map((group) => (
          <div key={group.id} className="mb-2">
            {/* Group Header */}
            <div className="flex items-center justify-between p-2 hover:bg-slate-800/50 rounded cursor-pointer group/header">
              <div className="flex items-center gap-2">
                <ChevronDown className="w-3.5 h-3.5 text-slate-500" />
                {group.icon}
                <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">{t(group.nameKey)}</span>
              </div>
            </div>
            
            {/* Layers in Group */}
            <div className="ltr:pl-6 rtl:pr-6 space-y-1 mt-1">
              {group.layers.map(layer => (
                <div 
                  key={layer.id} 
                  className={`flex items-center justify-between p-2 rounded text-xs transition-colors ${layer.active ? 'bg-slate-800/80 text-white' : 'text-slate-500 hover:bg-slate-800/30'}`}
                >
                  <div className="flex items-center gap-2 cursor-pointer flex-1" onClick={() => toggleLayer(group.id, layer.id)}>
                    <div className={`w-2 h-2 rounded-full ${layer.color} ${layer.active ? 'shadow-[0_0_8px_currentColor]' : 'opacity-30'}`} />
                    <span className="truncate">{t(layer.nameKey)}</span>
                  </div>
                  
                  <div className="flex items-center gap-2 opacity-0 group-hover/header:opacity-100 transition-opacity">
                    <Settings2 className="w-3.5 h-3.5 text-slate-500 hover:text-cyan-400 cursor-pointer" />
                    <button onClick={() => toggleLayer(group.id, layer.id)}>
                      {layer.active ? <Eye className="w-3.5 h-3.5 text-cyan-500" /> : <EyeOff className="w-3.5 h-3.5 text-slate-600" />}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </aside>
  );
}
