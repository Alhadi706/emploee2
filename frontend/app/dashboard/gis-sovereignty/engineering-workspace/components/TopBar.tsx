'use client';

import React from 'react';
import { MousePointer2, Settings, Download, Trash2, Edit2, Hexagon, Maximize, AlertTriangle, Play, FileUp, FileText, ChevronDown, Ruler, Type, Crosshair, Map as MapIcon, Layers } from 'lucide-react';
import { useWorkspaceStore } from '@/store/workspaceStore';
import { useMapStore } from '@/store/mapStore';
import { useProjectStore } from '@/store/projectStore';
import { useLayerStore } from '@/store/layerStore';

export default function TopBar() {
  const { editingState, setEditingState } = useWorkspaceStore();
  const { setBaseMap, baseMap } = useMapStore();
  const [showBaseMapMenu, setShowBaseMapMenu] = React.useState(false);
  const activeProjectId = useProjectStore(s => s.activeProjectId);
  const activeLayerId = useLayerStore(s => s.activeLayerId);

  const tools = [
    { icon: MousePointer2, label: 'تحديد', state: 'idle', active: editingState === 'idle' },
    { icon: Edit2, label: 'رسم خط', state: 'line', active: editingState === 'line' },
    { icon: Hexagon, label: 'رسم مساحة', state: 'polygon', active: editingState === 'polygon' },
    { icon: MapIcon, label: 'تحديد نقطة', state: 'point', active: editingState === 'point' },
    { icon: Ruler, label: 'قياس مسافة', state: 'measure-distance', active: editingState === 'measure-distance' },
    { icon: Maximize, label: 'قياس مساحة', state: 'measure-area', active: editingState === 'measure-area' },
    { icon: Crosshair, label: 'فحص إحداثيات', state: 'inspect-coordinate', active: editingState === 'inspect-coordinate' },
    { icon: Trash2, label: 'حذف', state: 'delete', active: editingState === 'delete', danger: true },
  ];

  return (
    <div className="h-16 bg-gray-900 border-b border-gray-800 flex items-center justify-between px-6 shrink-0 relative z-30">
      <div className="flex items-center gap-2" dir="rtl">
        {tools.map((tool, index) => {
          const Icon = tool.icon;
          return (
            <button
              key={index}
              onClick={() => {
                if (['line', 'polygon', 'point'].includes(tool.state)) {
                  if (!activeProjectId) {
                    alert('يرجى اختيار أو إنشاء مشروع أولاً قبل البدء بالرسم.');
                    return;
                  }
                  if (!activeLayerId) {
                    alert('يرجى اختيار أو إنشاء طبقة ضمن المشروع الحالي قبل البدء بالرسم.');
                    return;
                  }
                }
                setEditingState(tool.state as any);
              }}
              className={`p-2 rounded-lg tooltip-trigger flex items-center justify-center transition-all ${
                tool.active
                  ? tool.danger ? 'bg-red-500/20 text-red-400 border border-red-500/50' : 'bg-indigo-500/20 text-indigo-400 border border-indigo-500/50'
                  : 'text-gray-400 hover:text-white hover:bg-gray-800 border border-transparent'
              } ${(!activeProjectId || !activeLayerId) && ['line', 'polygon', 'point'].includes(tool.state) ? 'opacity-50 cursor-not-allowed' : ''}`}
            >
              <Icon className="w-5 h-5 relative" />
              <span className="tooltip">{tool.label}</span>
            </button>
          );
        })}
      </div>

      <div className="flex items-center gap-4 text-sm" dir="rtl">
        <button className="flex items-center gap-2 bg-gray-800 hover:bg-gray-700 text-gray-200 px-4 py-2 rounded-lg transition-colors border border-gray-700">
          <FileUp className="w-4 h-4" />
          <span>رفع ملفات مكانية</span>
        </button>
        <button className="flex items-center gap-2 bg-gray-800 hover:bg-gray-700 text-gray-200 px-4 py-2 rounded-lg transition-colors border border-gray-700">
          <FileText className="w-4 h-4" />
          <span>طلب تقرير فني</span>
        </button>

        <div className="relative">
          <button 
            onClick={() => setShowBaseMapMenu(!showBaseMapMenu)}
            className="flex items-center gap-2 bg-gray-800 hover:bg-gray-700 text-white px-4 py-2 rounded-lg border border-gray-700 transition"
          >
            <Layers className="w-4 h-4" />
            <span>طبقة الأساس</span>
            <ChevronDown className="w-4 h-4" />
          </button>
          
          {showBaseMapMenu && (
            <div className="absolute top-full mt-2 left-0 w-56 bg-gray-800 border border-gray-700 rounded-lg shadow-xl overflow-hidden z-50">
              <button onClick={() => { setBaseMap('dark'); setShowBaseMapMenu(false); }} className={`w-full text-right px-4 py-3 hover:bg-gray-700 ${baseMap === 'dark' ? 'text-indigo-400 bg-gray-700/50' : 'text-gray-200'}`}>خريطة داكنة (Dark Matter)</button>
              <button onClick={() => { setBaseMap('light'); setShowBaseMapMenu(false); }} className={`w-full text-right px-4 py-3 hover:bg-gray-700 ${baseMap === 'light' ? 'text-indigo-400 bg-gray-700/50' : 'text-gray-200'}`}>خريطة فاتحة (Positron)</button>
              <button onClick={() => { setBaseMap('osm'); setShowBaseMapMenu(false); }} className={`w-full text-right px-4 py-3 hover:bg-gray-700 ${baseMap === 'osm' ? 'text-indigo-400 bg-gray-700/50' : 'text-gray-200'}`}>خريطة أساسية (OSM)</button>
              <button onClick={() => { setBaseMap('satellite'); setShowBaseMapMenu(false); }} className={`w-full text-right px-4 py-3 hover:bg-gray-700 ${baseMap === 'satellite' ? 'text-indigo-400 bg-gray-700/50' : 'text-gray-200'}`}>القمر الصناعي (High-Res)</button>
              <button onClick={() => { setBaseMap('terrain'); setShowBaseMapMenu(false); }} className={`w-full text-right px-4 py-3 hover:bg-gray-700 ${baseMap === 'terrain' ? 'text-indigo-400 bg-gray-700/50' : 'text-gray-200'}`}>تضاريس / ارتفاعات (DEM)</button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
