import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Map, Feature } from 'ol';
import VectorSource from 'ol/source/Vector';
import { Draw, Modify, Select, Snap } from 'ol/interaction';
import { MousePointer2, MapPin, Route, Square, Edit3, Trash2, Ruler, Focus } from 'lucide-react';

interface EngineeringToolbarProps {
  map: Map | null;
  drawSource: VectorSource | null;
}

export default function EngineeringToolbar({ map, drawSource }: EngineeringToolbarProps) {
  const { t } = useTranslation();
  const [activeTool, setActiveTool] = useState<'select' | 'point' | 'line' | 'polygon' | 'modify' | 'delete' | 'measure-dist' | 'measure-area' | 'snap'>('select');

  useEffect(() => {
    if (!map || !drawSource) return;

    // Clear all existing map interactions that we've added
    map.getInteractions().getArray().slice().forEach(interaction => {
      if (interaction instanceof Draw || interaction instanceof Modify || interaction instanceof Select || interaction instanceof Snap) {
        if ((interaction as any).get('isGISTool')) {
          map.removeInteraction(interaction);
        }
      }
    });

    let currentInteraction: any = null;

    if (activeTool === 'point' || activeTool === 'line' || activeTool === 'polygon') {
      const typeMap = {
        point: 'Point',
        line: 'LineString',
        polygon: 'Polygon'
      };
      
      currentInteraction = new Draw({
        source: drawSource,
        type: typeMap[activeTool as 'point' | 'line' | 'polygon'] as 'Point' | 'LineString' | 'Polygon',
      });
      currentInteraction.set('isGISTool', true);
      map.addInteraction(currentInteraction);

      const snap = new Snap({ source: drawSource });
      snap.set('isGISTool', true);
      map.addInteraction(snap);
    } 
    else if (activeTool === 'modify') {
      currentInteraction = new Modify({ source: drawSource });
      currentInteraction.set('isGISTool', true);
      map.addInteraction(currentInteraction);
      
      const snap = new Snap({ source: drawSource });
      snap.set('isGISTool', true);
      map.addInteraction(snap);
    }
    else if (activeTool === 'delete') {
      currentInteraction = new Select();
      currentInteraction.set('isGISTool', true);
      
      currentInteraction.on('select', (event: any) => {
        if (event.selected.length > 0) {
          event.selected.forEach((feature: Feature) => {
            drawSource.removeFeature(feature);
          });
          currentInteraction.getFeatures().clear();
        }
      });
      
      map.addInteraction(currentInteraction);
    }
    else if (activeTool === 'select') {
      currentInteraction = new Select();
      currentInteraction.set('isGISTool', true);
      map.addInteraction(currentInteraction);
    }

    return () => {
      if (currentInteraction && map) {
        map.removeInteraction(currentInteraction);
      }
    };
  }, [map, activeTool, drawSource]);

  const tools = [
    { id: 'select', icon: MousePointer2, label: 'Select' },
    { id: 'point', icon: MapPin, label: 'Draw Point' },
    { id: 'line', icon: Route, label: 'Draw Line' },
    { id: 'polygon', icon: Square, label: 'Draw Polygon' },
    { id: 'modify', icon: Edit3, label: 'Modify' },
    { id: 'delete', icon: Trash2, label: 'Delete' },
    { id: 'snap', icon: Focus, label: 'Toggle Snap' },
    { id: 'measure-dist', icon: Ruler, label: 'Measure Distance' },
    { id: 'measure-area', icon: Square, label: 'Measure Area' },
  ];

  return (
    <div className="absolute top-4 ltr:right-4 rtl:left-4 z-40 bg-slate-900/90 backdrop-blur border border-slate-700 rounded-lg p-1.5 flex flex-col gap-1 shadow-lg shadow-cyan-900/20">
      {tools.map((tool) => {
        const Icon = tool.icon;
        const isActive = activeTool === tool.id;
        return (
          <button
            key={tool.id}
            onClick={() => setActiveTool(tool.id as any)}
            title={tool.label}
            className={`p-2 rounded transition-colors group relative ${
              isActive 
                ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/50' 
                : 'text-slate-400 hover:text-white hover:bg-slate-800'
            }`}
          >
            <Icon className="w-5 h-5" />
            
            {/* Tooltip */}
            <div className={`absolute hidden group-hover:block whitespace-nowrap bg-slate-800 text-xs text-slate-200 px-2 py-1 rounded 
              ltr:right-full ltr:mr-2 rtl:left-full rtl:ml-2 top-1/2 -translate-y-1/2 shadow-lg z-50`}>
              {tool.label}
            </div>
          </button>
        );
      })}
    </div>
  );
}
