'use client';

import React, { useEffect, useMemo } from 'react';
import dynamic from 'next/dynamic';
import { ShieldAlert, Activity, GitCommit, AlertTriangle, ChevronRight } from 'lucide-react';
import Link from 'next/link';
import { useWorkspaceStore } from '../../../../store/workspaceStore';
import { useProjectStore } from '../../../../store/projectStore';
import { useLayerStore } from '../../../../store/layerStore';

const MapCanvas = dynamic(() => import('../engineering-workspace/components/MapCanvas'), { ssr: false });

export default function SpatialAnalytics() {
  const loadProjects = useProjectStore(s => s.loadProjects);
  const activeProjectId = useProjectStore(s => s.activeProjectId);
  const loadLayers = useLayerStore(s => s.loadLayers);
  
  const loadAssets = useWorkspaceStore(s => s.loadAssets);
  const loadEvents = useWorkspaceStore(s => s.loadEvents);
  const loadTemporalPatterns = useWorkspaceStore(s => s.loadTemporalPatterns);
  const setEditingState = useWorkspaceStore(s => s.setEditingState);

  const temporalPatterns = useWorkspaceStore(s => s.temporalPatterns) || [];
  const events = useWorkspaceStore(s => s.events) || [];
  const features = useWorkspaceStore(s => s.features) || [];

  useEffect(() => {
    loadProjects();
    setEditingState('idle'); // Ensure no editing tools active
    if(loadEvents) loadEvents();
    if(loadTemporalPatterns) loadTemporalPatterns();
  }, [loadProjects, setEditingState, loadEvents, loadTemporalPatterns]);

  useEffect(() => {
    if (activeProjectId) {
      loadLayers(activeProjectId);
      loadAssets(activeProjectId);
    }
  }, [activeProjectId, loadLayers, loadAssets]);

  const riskClusters = useMemo(() => {
    return temporalPatterns.filter(p => p.analysis_type === 'DEGRADATION_CLUSTER');
  }, [temporalPatterns]);

  const recurringFailures = useMemo(() => {
    return temporalPatterns.filter(p => p.analysis_type === 'RECURRING_FAILURE');
  }, [temporalPatterns]);

  return (
    <div className="flex flex-col h-[calc(100vh-80px)] w-full bg-slate-950 text-slate-200 overflow-hidden" dir="rtl">
      
      {/* Top Header */}
      <div className="h-16 border-b border-slate-800 bg-slate-900/50 backdrop-blur-md flex items-center px-6 justify-between shrink-0">
        <div className="flex items-center gap-4">
          <Link href="/dashboard/gis-sovereignty" className="p-2 hover:bg-slate-800 rounded-lg transition-colors text-slate-400 hover:text-white">
            <ChevronRight className="w-5 h-5" />
          </Link>
          <div className="h-8 w-1 bg-purple-500 rounded-full"></div>
          <div>
            <h1 className="text-xl font-bold font-mono text-white flex items-center gap-2">
              <Activity className="w-5 h-5 text-purple-400" />
              التحليل المكاني المتقدم
            </h1>
            <p className="text-xs text-slate-400">تحليل التضاريس والتنبؤ المكاني (Spatial Analytics)</p>
          </div>
        </div>
      </div>

      <div className="flex flex-1 overflow-hidden">
        {/* Right Panel - Analytics */}
        <div className="w-[420px] shrink-0 border-l border-slate-800 bg-slate-900/40 p-4 space-y-6 overflow-y-auto">
          
          <div className="bg-slate-800/30 rounded-xl p-5 border border-slate-700">
            <h2 className="text-sm font-semibold text-slate-300 mb-4 flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-rose-400" />
              المناطق عالية المخاطر (Risk Clusters)
            </h2>
            <div className="space-y-3">
              {riskClusters.length === 0 ? (
                <div className="text-sm text-slate-500 text-center py-4">لا توجد عناقيد خطرة حالياً</div>
              ) : (
                riskClusters.map(rc => (
                  <div key={rc.analysis_id} className="p-3 bg-slate-950/50 rounded-lg border border-rose-900/30">
                    <div className="flex justify-between items-start mb-2">
                      <span className="text-xs font-bold text-rose-400">عنقود تآكل استراتيجي</span>
                      <span className="text-[10px] bg-rose-500/10 text-rose-300 px-2 py-1 rounded">الثقة: {Math.round(rc.confidence_score*100)}%</span>
                    </div>
                    <p className="text-xs text-slate-400">{rc.detected_pattern}</p>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="bg-slate-800/30 rounded-xl p-5 border border-slate-700">
            <h2 className="text-sm font-semibold text-slate-300 mb-4 flex items-center gap-2">
              <GitCommit className="w-4 h-4 text-orange-400" />
              التسلسل الزمني للأعطال المتكررة
            </h2>
            <div className="space-y-3">
              {recurringFailures.length === 0 ? (
                <div className="text-sm text-slate-500 text-center py-4">لا توجد بلاغات تكرارية</div>
              ) : (
                recurringFailures.map(rf => (
                  <div key={rf.analysis_id} className="p-3 bg-slate-950/50 rounded-lg border border-orange-900/30">
                    <div className="flex justify-between items-start mb-2">
                      <span className="text-xs font-bold text-orange-400">عطل هيكلي متكرر</span>
                      <span className="text-[10px] text-slate-500">أصل: {rf.asset_id}</span>
                    </div>
                    <p className="text-xs text-slate-400">{rf.detected_pattern}</p>
                  </div>
                ))
              )}
            </div>
          </div>

        </div>

        {/* Map Canvas */}
        <main className="flex-1 relative bg-slate-950">
          <MapCanvas isMonitoringMode={true} />
          
          <div className="absolute top-4 left-4 bg-slate-900/80 backdrop-blur-md p-3 rounded-lg border border-slate-700 shadow-xl">
             <h3 className="text-xs font-bold text-slate-300 mb-2">طبقات التحليل (Analysis Layers)</h3>
             <div className="flex flex-col gap-2">
                 <label className="flex items-center gap-2 text-xs text-slate-400 cursor-pointer">
                    <input type="checkbox" defaultChecked className="rounded border-slate-700 bg-slate-900" />
                    كثافة التنبيهات (Alert Density)
                 </label>
                 <label className="flex items-center gap-2 text-xs text-slate-400 cursor-pointer">
                    <input type="checkbox" defaultChecked className="rounded border-slate-700 bg-slate-900" />
                    بؤر المخاطر (Risk Zones)
                 </label>
                 <label className="flex items-center gap-2 text-xs text-slate-400 cursor-pointer">
                    <input type="checkbox" defaultChecked className="rounded border-slate-700 bg-slate-900" />
                    الأصول المتآكلة (Degrading Assets)
                 </label>
             </div>
          </div>
        </main>
      </div>

    </div>
  );
}
