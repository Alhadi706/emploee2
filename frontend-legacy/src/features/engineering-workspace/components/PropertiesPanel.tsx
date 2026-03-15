import React, { useState } from 'react';
import { AlignLeft, X } from 'lucide-react';

export default function PropertiesPanel() {
  const [properties, setProperties] = useState({
    name: 'New Asset',
    assetType: 'Pipeline',
    department: 'Water Infrastructure',
    status: 'draft',
    notes: 'Requires review'
  });

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    setProperties(prev => ({ ...prev, [e.target.name]: e.target.value }));
  };

  return (
    <aside className="w-80 border-l rtl:border-r rtl:border-l-0 border-slate-800 bg-slate-900/95 backdrop-blur shrink-0 flex flex-col h-full z-10 shadow-xl shadow-black/50">
      <div className="p-3 border-b border-slate-800 bg-slate-950/50 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <AlignLeft className="w-4 h-4 text-cyan-500" />
          <h2 className="text-xs font-bold text-white uppercase tracking-widest">Properties</h2>
        </div>
        <button className="text-slate-500 hover:text-white transition-colors">
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {/* Name */}
        <div className="space-y-1">
          <label className="text-xs font-medium text-slate-400">Name</label>
          <input 
            type="text" 
            name="name"
            value={properties.name}
            onChange={handleChange}
            className="w-full bg-slate-950 border border-slate-700 rounded text-sm px-3 py-1.5 focus:outline-none focus:border-cyan-500 text-slate-200 transition-colors"
          />
        </div>

        {/* Asset Type */}
        <div className="space-y-1">
          <label className="text-xs font-medium text-slate-400">Asset Type</label>
          <select 
            name="assetType"
            value={properties.assetType}
            onChange={handleChange}
            className="w-full bg-slate-950 border border-slate-700 rounded text-sm px-3 py-1.5 focus:outline-none focus:border-cyan-500 text-slate-200 transition-colors"
          >
            <option>Pipeline</option>
            <option>Pump Station</option>
            <option>Sensor</option>
            <option>Zone</option>
          </select>
        </div>

        {/* Department */}
        <div className="space-y-1">
          <label className="text-xs font-medium text-slate-400">Department</label>
          <select 
            name="department"
            value={properties.department}
            onChange={handleChange}
            className="w-full bg-slate-950 border border-slate-700 rounded text-sm px-3 py-1.5 focus:outline-none focus:border-cyan-500 text-slate-200 transition-colors"
          >
            <option>Water Infrastructure</option>
            <option>Power Grid</option>
            <option>Maintenance</option>
          </select>
        </div>

        {/* Status */}
        <div className="space-y-1">
          <label className="text-xs font-medium text-slate-400">Lifecycle Status</label>
          <select 
            name="status"
            value={properties.status}
            onChange={handleChange}
            className="w-full bg-slate-950 border border-slate-700 rounded text-sm px-3 py-1.5 focus:outline-none focus:border-cyan-500 text-slate-200 transition-colors"
          >
            <option value="draft">Draft / Planned</option>
            <option value="active">Active</option>
            <option value="maintenance">Under Maintenance</option>
            <option value="decommissioned">Decommissioned</option>
          </select>
        </div>

        {/* Notes */}
        <div className="space-y-1">
          <label className="text-xs font-medium text-slate-400">Notes</label>
          <textarea 
            name="notes"
            value={properties.notes}
            onChange={handleChange}
            rows={4}
            className="w-full bg-slate-950 border border-slate-700 rounded text-sm px-3 py-1.5 focus:outline-none focus:border-cyan-500 text-slate-200 transition-colors resize-none"
          />
        </div>

        <button className="w-full bg-cyan-600 hover:bg-cyan-500 text-white text-sm font-medium py-2 rounded transition-colors mt-4">
          Save Changes
        </button>
      </div>
    </aside>
  );
}
