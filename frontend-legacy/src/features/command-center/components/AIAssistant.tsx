import React from 'react';
import { Brain, MessageSquare, Zap, Target, ShieldAlert, Sparkles, ChevronRight, Activity } from 'lucide-react';

export default function AIAssistant() {
  return (
    <aside className="w-80 bg-slate-900/90 backdrop-blur-md border-l border-slate-800 flex flex-col z-30 shrink-0 h-full">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="p-1.5 bg-purple-500/20 rounded border border-purple-500/30">
            <Brain className="w-4 h-4 text-purple-400" />
          </div>
          <div>
            <h2 className="font-semibold text-sm tracking-wide text-white">COGNITIVE ENGINE</h2>
            <p className="text-[10px] text-purple-400/80">Engineering AI Advisor</p>
          </div>
        </div>
        <span className="flex h-2 w-2 rounded-full bg-green-500 shadow-[0_0_8px_#22c55e]"></span>
      </div>

      {/* Suggested Actions (Context Aware) */}
      <div className="p-4 border-b border-slate-800 bg-slate-950/30">
        <span className="text-[10px] font-semibold text-slate-500 uppercase tracking-widest mb-3 block">Quick Actions</span>
        <div className="flex flex-wrap gap-2">
          <button className="flex items-center gap-1.5 px-2 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded text-xs text-slate-300 transition-colors">
            <ShieldAlert className="w-3 h-3 text-orange-400" /> Analyze Risk
          </button>
          <button className="flex items-center gap-1.5 px-2 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded text-xs text-slate-300 transition-colors">
            <Activity className="w-3 h-3 text-cyan-400" /> Predict Failures
          </button>
          <button className="flex items-center gap-1.5 px-2 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded text-xs text-slate-300 transition-colors">
            <Target className="w-3 h-3 text-purple-400" /> Generate Report
          </button>
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        
        {/* User Message */}
        <div className="flex items-start gap-3 justify-end">
          <div className="bg-slate-800 border border-slate-700 p-3 rounded-lg rounded-tr-none text-sm text-slate-200 max-w-[85%]">
            Are there any anomalies in the Sarir-Tazerbo pipeline pressure today?
          </div>
        </div>

        {/* AI Response with Reasoning */}
        <div className="flex items-start gap-3">
          <div className="w-6 h-6 rounded bg-purple-500/20 border border-purple-500/30 flex items-center justify-center shrink-0 mt-1">
            <Sparkles className="w-3 h-3 text-purple-400" />
          </div>
          <div className="bg-slate-900 border border-purple-500/20 shadow-[0_0_15px_rgba(168,85,247,0.05)] p-3 rounded-lg rounded-tl-none text-sm text-slate-300 max-w-[85%]">
            <p className="mb-2">
              Yes, I detected a <span className="text-orange-400 font-medium">4.2% pressure drop</span> at Pump Station #4 between 02:00 and 04:30 AM.
            </p>
            
            {/* Expendable Reasoning UI */}
            <div className="mt-3 border border-slate-700 rounded bg-slate-950 overflow-hidden">
              <div className="px-3 py-1.5 bg-slate-800/50 flex items-center justify-between cursor-pointer hover:bg-slate-800">
                <span className="text-xs text-slate-400 flex items-center gap-1"><Brain className="w-3 h-3" /> View Reasoning Path</span>
                <ChevronRight className="w-3 h-3 text-slate-500" />
              </div>
              {/* If expanded, shows steps - statically expanded for mock */}
              <div className="p-3 text-[11px] font-mono text-slate-500 border-t border-slate-800 space-y-1.5 bg-black">
                <div className="flex gap-2">
                  <span className="text-purple-500">[1]</span>
                  <span>Query telemetry DB for PS-4 (last 24h)</span>
                </div>
                <div className="flex gap-2">
                  <span className="text-purple-500">[2]</span>
                  <span>Compare with baseline LSTM model prediction</span>
                </div>
                <div className="flex gap-2">
                  <span className="text-purple-500">[3]</span>
                  <span>Cross-reference maintenance logs (No planned tasks found)</span>
                </div>
                <div className="flex gap-2 text-cyan-400">
                  <span className="text-cyan-500">→</span>
                  <span>Conclusion: Unplanned pressure drop event.</span>
                </div>
              </div>
            </div>

            <div className="mt-3 pt-3 border-t border-slate-800/50 flex gap-2">
              <button className="text-[11px] px-2 py-1 bg-purple-500/10 text-purple-400 hover:bg-purple-500/20 rounded border border-purple-500/30 transition-colors">
                Show on Map
              </button>
              <button className="text-[11px] px-2 py-1 bg-slate-800 text-slate-400 hover:text-white rounded border border-slate-700 transition-colors">
                Create Work Order
              </button>
            </div>
          </div>
        </div>

      </div>

      {/* Input Area */}
      <div className="p-4 border-t border-slate-800 bg-slate-950 relative">
        <textarea 
          placeholder="Ask spatial intelligence..." 
          className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-3 pr-10 py-3 text-sm focus:outline-none focus:border-purple-500 focus:ring-1 focus:ring-purple-500 text-white resize-none scrollbar-hide"
          rows={1}
        />
        <button className="absolute right-6 top-6 text-purple-500 hover:text-purple-400 transition-colors bg-purple-500/10 p-1.5 rounded">
          <Zap className="w-4 h-4" />
        </button>
      </div>
    </aside>
  );
}