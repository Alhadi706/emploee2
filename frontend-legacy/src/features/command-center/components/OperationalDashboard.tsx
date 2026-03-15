import React from 'react';
import { Activity, Droplet, Wrench, ShieldAlert, DollarSign } from 'lucide-react';

export default function OperationalDashboard({ className = '' }: { className?: string }) {
  return (
    <footer className={`h-40 bg-slate-900/80 backdrop-blur-md border-t border-slate-800 z-10 p-4 shrink-0 overflow-y-auto w-full ${className}`}>
      <div className="flex items-center gap-2 mb-3">
        <Activity className="w-4 h-4 text-cyan-500" />
        <h2 className="font-semibold text-xs tracking-wider uppercase text-slate-300">Live Operational Telemetry - Sarir-Tazerbo System</h2>
      </div>
      
      <div className="grid grid-cols-5 gap-4">
        {/* KPI 1 */}
        <div className="bg-slate-950/50 p-3 rounded-lg border border-slate-800/80 hover:border-cyan-500/50 transition-colors">
          <div className="text-slate-400 text-[10px] uppercase tracking-wider mb-1 flex justify-between items-center">
            <span>Flow Rate</span>
            <Activity className="w-3 h-3 text-green-500" />
          </div>
          <div className="text-xl font-light text-white">1.2M <span className="text-xs text-slate-500">m³/d</span></div>
          <div className="text-[10px] text-green-400 mt-1 font-medium">+2.4% vs Baseline</div>
        </div>

        {/* KPI 2 */}
        <div className="bg-slate-950/50 p-3 rounded-lg border border-slate-800/80 hover:border-blue-500/50 transition-colors">
          <div className="text-slate-400 text-[10px] uppercase tracking-wider mb-1 flex justify-between items-center">
            <span>Water Quality Index</span>
            <Droplet className="w-3 h-3 text-blue-400" />
          </div>
          <div className="text-xl font-light text-white">98.5 <span className="text-xs text-slate-500">/ 100</span></div>
          <div className="text-[10px] text-slate-500 mt-1">All nodes optimal</div>
        </div>

        {/* KPI 3 (Alert State) */}
        <div className="bg-orange-950/20 p-3 rounded-lg border border-orange-900/50 hover:border-orange-500/80 transition-colors">
          <div className="text-orange-400/80 text-[10px] uppercase tracking-wider mb-1 flex justify-between items-center">
            <span>Active Alerts</span>
            <ShieldAlert className="w-3 h-3 text-orange-500" />
          </div>
          <div className="text-xl font-light text-orange-100">3 <span className="text-xs text-orange-500/50">Critical</span></div>
          <div className="text-[10px] text-orange-400 mt-1 font-medium">Pressure drop in PS-4</div>
        </div>

        {/* KPI 4 */}
        <div className="bg-slate-950/50 p-3 rounded-lg border border-slate-800/80 hover:border-slate-500/50 transition-colors">
          <div className="text-slate-400 text-[10px] uppercase tracking-wider mb-1 flex justify-between items-center">
            <span>Pending Maintenance</span>
            <Wrench className="w-3 h-3 text-slate-400" />
          </div>
          <div className="text-xl font-light text-white">12 <span className="text-xs text-slate-500">Tasks</span></div>
          <div className="text-[10px] text-yellow-500 mt-1 font-medium">2 Due today</div>
        </div>

        {/* KPI 5 */}
        <div className="bg-slate-950/50 p-3 rounded-lg border border-slate-800/80 hover:border-green-500/50 transition-colors">
          <div className="text-slate-400 text-[10px] uppercase tracking-wider mb-1 flex justify-between items-center">
            <span>Est. Operation Cost</span>
            <DollarSign className="w-3 h-3 text-green-400" />
          </div>
          <div className="text-xl font-light text-white">42.5K <span className="text-xs text-slate-500">LYD/d</span></div>
          <div className="text-[10px] text-green-400 mt-1 font-medium">-1.2% efficiency gain</div>
        </div>

      </div>
    </footer>
  );
}