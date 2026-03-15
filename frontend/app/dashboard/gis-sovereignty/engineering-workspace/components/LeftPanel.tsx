'use client';

import React, { useState } from 'react';
import { Layers, Eye, EyeOff, Search, ChevronUp, ChevronDown, Plus, Trash2, Edit2, Check, X, FolderKanban } from 'lucide-react';
import { useLayerStore } from '@/store/layerStore';
import { useProjectStore } from '@/store/projectStore';

export default function LeftPanel() {
  const { projects, activeProjectId, addProject, setActiveProject } = useProjectStore();
  const { layers, activeLayerId, setActiveLayer, toggleLayerVisibility, reorderLayer, addLayer, removeLayer, renameLayer } = useLayerStore();
  
  const [isAddingProject, setIsAddingProject] = useState(false);
  const [newProjectData, setNewProjectData] = useState({ name: '', description: '', owner: '', organization: '', start_date: '' });

  const [isAddingLayer, setIsAddingLayer] = useState(false);
  const [newLayerData, setNewLayerData] = useState({
    name: '', layer_type: '', description: '', owner_name: '', owner_email: '', owner_phone: '', department: ''
  });

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState('');

  // Get layers for active project
  const projectLayers = layers.filter(l => l.projectId === activeProjectId);

  const handleAddProject = () => {
    if (newProjectData.name.trim()) {
      addProject(newProjectData);
      setNewProjectData({ name: '', description: '', owner: '', organization: '', start_date: '' });
      setIsAddingProject(false);
    }
  };

  const handleAddLayer = () => {
    if (newLayerData.name.trim() && activeProjectId) {
      addLayer({
        ...newLayerData,
        projectId: activeProjectId
      });
      setNewLayerData({ name: '', layer_type: '', description: '', owner_name: '', owner_email: '', owner_phone: '', department: '' });
      setIsAddingLayer(false);
    }
  };

  const handleRename = (id: string) => {
    if (editName.trim()) {
      renameLayer(id, editName.trim());
      setEditingId(null);
    }
  };

  return (
    <div className="w-80 bg-gray-900 border-l border-gray-800 flex flex-col h-full shadow-2xl z-20">
      
      {/* Project Section */}
      <div className="p-4 border-b border-gray-800 bg-gray-900">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-bold text-gray-400 flex items-center gap-2">
            <FolderKanban className="w-4 h-4" />
            المشروع الحالي
          </h2>
          <button onClick={() => setIsAddingProject(true)} className="p-1 bg-indigo-600/20 text-indigo-400 rounded hover:bg-indigo-600/40 transition" title="مشروع جديد">
            <Plus className="w-3.5 h-3.5" />
          </button>
        </div>

        {isAddingProject ? (
          <div className="bg-gray-800 p-3 rounded-lg border border-gray-700 space-y-2 mb-3">
            <input type="text" placeholder="اسم المشروع" value={newProjectData.name} onChange={e => setNewProjectData({...newProjectData, name: e.target.value})} className="w-full bg-gray-900 border border-gray-700 text-white rounded px-2 py-1.5 text-sm" dir="rtl" />
            <input type="text" placeholder="الوصف" value={newProjectData.description} onChange={e => setNewProjectData({...newProjectData, description: e.target.value})} className="w-full bg-gray-900 border border-gray-700 text-white rounded px-2 py-1.5 text-sm" dir="rtl" />
            <input type="text" placeholder="المالك / المهندس" value={newProjectData.owner} onChange={e => setNewProjectData({...newProjectData, owner: e.target.value})} className="w-full bg-gray-900 border border-gray-700 text-white rounded px-2 py-1.5 text-sm" dir="rtl" />
            <div className="flex gap-2 justify-end pt-2">
              <button onClick={() => setIsAddingProject(false)} className="text-xs text-gray-400 hover:text-white px-2 py-1">إلغاء</button>
              <button onClick={handleAddProject} className="text-xs bg-indigo-600 text-white px-3 py-1 rounded">حفظ</button>
            </div>
          </div>
        ) : (
          <select 
            value={activeProjectId || ''} 
            onChange={(e) => { setActiveLayer(''); setActiveProject(e.target.value); }}
            className="w-full bg-gray-800 border border-gray-700 text-white rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500 mb-2"
            dir="rtl"
          >
            {projects.map(p => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
        )}
      </div>

      {/* Layer Section */}
      <div className="p-4 border-b border-gray-800">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <Layers className="w-5 h-5 text-indigo-400" />
            الطبقات الهندسية
          </h2>
          <button 
            onClick={() => setIsAddingLayer(true)} 
            disabled={!activeProjectId}
            className={`p-1.5 rounded-md transition ${activeProjectId ? 'bg-indigo-600/20 text-indigo-400 hover:bg-indigo-600/40' : 'bg-gray-800 text-gray-600 cursor-not-allowed'}`}
          >
            <Plus className="w-4 h-4" />
          </button>
        </div>
        
        {isAddingLayer && (
          <div className="bg-gray-800 p-3 rounded-lg border border-gray-700 space-y-2 mb-4">
            <h3 className="text-xs font-bold text-gray-400 mb-2">بيانات الطبقة والملكية</h3>
            <input type="text" placeholder="اسم الطبقة *" value={newLayerData.name} onChange={e => setNewLayerData({...newLayerData, name: e.target.value})} className="w-full bg-gray-900 border border-gray-700 text-white rounded px-2 py-1 text-xs" dir="rtl" />
            <input type="text" placeholder="وصف الطبقة" value={newLayerData.description} onChange={e => setNewLayerData({...newLayerData, description: e.target.value})} className="w-full bg-gray-900 border border-gray-700 text-white rounded px-2 py-1 text-xs" dir="rtl" />
            <div className="grid grid-cols-2 gap-2">
              <input type="text" placeholder="اسم المالك *" value={newLayerData.owner_name} onChange={e => setNewLayerData({...newLayerData, owner_name: e.target.value})} className="w-full bg-gray-900 border border-gray-700 text-white rounded px-2 py-1 text-xs" dir="rtl" />
              <input type="text" placeholder="القسم *" value={newLayerData.department} onChange={e => setNewLayerData({...newLayerData, department: e.target.value})} className="w-full bg-gray-900 border border-gray-700 text-white rounded px-2 py-1 text-xs" dir="rtl" />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <input type="text" placeholder="الجوال" value={newLayerData.owner_phone} onChange={e => setNewLayerData({...newLayerData, owner_phone: e.target.value})} className="w-full bg-gray-900 border border-gray-700 text-white rounded px-2 py-1 text-xs" dir="rtl" />
              <input type="email" placeholder="البريد الإلكتروني" value={newLayerData.owner_email} onChange={e => setNewLayerData({...newLayerData, owner_email: e.target.value})} className="w-full bg-gray-900 border border-gray-700 text-white rounded px-2 py-1 text-xs" dir="rtl" />
            </div>
            <div className="flex gap-2 justify-end pt-2">
              <button onClick={() => setIsAddingLayer(false)} className="text-xs text-gray-400 hover:text-white px-2 py-1">إلغاء</button>
              <button onClick={handleAddLayer} className="text-xs bg-indigo-600 text-white px-3 py-1 rounded">إضافة</button>
            </div>
          </div>
        )}

        <div className="relative">
          <Search className="w-4 h-4 absolute right-3 top-3 text-gray-500" />
          <input
            type="text"
            placeholder="بحث في الطبقات..."
            className="w-full bg-gray-800 border border-gray-700 text-white rounded-lg pl-4 pr-10 py-2 text-sm focus:outline-none focus:border-indigo-500 transition-all placeholder:text-gray-500"
            dir="rtl"
          />
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 custom-scrollbar">
        <div className="space-y-2">
          {projectLayers.map((layer) => (
            <div
              key={layer.id}
              className={`group flex flex-col justify-between p-3 rounded-xl cursor-pointer transition-all border ${
                activeLayerId === layer.id
                  ? 'bg-indigo-600/10 border-indigo-500/50 shadow-[0_0_15px_rgba(99,102,241,0.1)]'
                  : 'bg-gray-800/50 border-gray-700/50 hover:bg-gray-800 hover:border-gray-600'
              }`}
              onClick={() => setActiveLayer(layer.id)}
            >
              <div className="flex items-center justify-between mb-2 w-full">
                <div className="flex items-center gap-2">
                  <div className={`w-3 h-3 rounded-full ${layer.color} shadow-[0_0_8px_currentColor] shrink-0`} />
                  {editingId === layer.id ? (
                    <input
                      type="text"
                      autoFocus
                      value={editName}
                      onChange={(e) => setEditName(e.target.value)}
                      onKeyDown={(e) => e.key === 'Enter' && handleRename(layer.id)}
                      onBlur={() => handleRename(layer.id)}
                      className="bg-gray-900 border border-gray-700 text-white rounded px-2 py-0.5 text-sm w-full"
                      onClick={(e) => e.stopPropagation()}
                    />
                  ) : (
                    <div className="text-right flex-1 truncate">
                      <span className="text-sm font-medium text-gray-200 block truncate">{layer.name}</span>
                      <span className="text-[10px] text-gray-500 block truncate">مسؤول: {layer.owner_name || 'غير محدد'}</span>
                    </div>
                  )}
                </div>
                
                <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                   <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setEditName(layer.name);
                      setEditingId(layer.id);
                    }}
                    className="p-1 px-1.5 text-gray-400 hover:text-white rounded"
                  >
                    <Edit2 className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      if(window.confirm(`هل أنت متأكد من حذف ${layer.name}؟`)) removeLayer(layer.id);
                    }}
                    className="p-1 px-1.5 text-red-500 hover:text-red-400 hover:bg-red-500/10 rounded"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between w-full mt-1 border-t border-gray-700/50 pt-2">
                <div className="flex items-center gap-1">
                  <div className="flex mx-1 border border-gray-700 rounded overflow-hidden">
                    <button onClick={(e) => { e.stopPropagation(); reorderLayer(layer.id, 'up'); }} className="text-gray-500 hover:text-white p-1 bg-gray-800 hover:bg-gray-700 border-l border-gray-700">
                      <ChevronUp className="w-3 h-3" />
                    </button>
                    <button onClick={(e) => { e.stopPropagation(); reorderLayer(layer.id, 'down'); }} className="text-gray-500 hover:text-white p-1 bg-gray-800 hover:bg-gray-700">
                      <ChevronDown className="w-3 h-3" />
                    </button>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-indigo-400 bg-indigo-400/10 px-2 py-0.5 rounded-md font-mono border border-indigo-500/20">
                    {layer.featureCount}
                  </span>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      toggleLayerVisibility(layer.id);
                    }}
                    className={`p-1 rounded transition-colors ${
                      layer.visible ? 'text-gray-400 hover:text-white' : 'text-gray-600'
                    }`}
                  >
                    {layer.visible ? <Eye className="w-4 h-4" /> : <EyeOff className="w-4 h-4" />}
                  </button>
                </div>
              </div>
            </div>
          ))}
          {projectLayers.length === 0 && (
             <div className="text-center text-gray-500 mt-10 text-sm">
                لا توجد طبقات مسجلة لهذا المشروع. قم بإنشاء طبقة جديدة.
             </div>
          )}
        </div>
      </div>
    </div>
  );
}
