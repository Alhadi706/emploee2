'use client';

import React, { useEffect, useMemo, useState } from 'react';
import dynamic from 'next/dynamic';
import { useProjectStore } from '../../../../store/projectStore';
import { useLayerStore } from '../../../../store/layerStore';
import { useWorkspaceStore } from '../../../../store/workspaceStore';
import { getCommandCenterUnifiedGeoJSON } from '@/lib/erpSpatialService';

const MapCanvas = dynamic(() => import('../engineering-workspace/components/MapCanvas'), { ssr: false });

export default function CommandCenter() {
  const loadProjects = useProjectStore(s => s.loadProjects);
  const projects = useProjectStore(s => s.projects);
  const activeProjectId = useProjectStore(s => s.activeProjectId);
  
  const loadLayers = useLayerStore(s => s.loadLayers);
  const layers = useLayerStore(s => s.layers);
  
  const loadAssets = useWorkspaceStore(s => s.loadAssets);
  const features = useWorkspaceStore(s => s.features);
  const events = useWorkspaceStore(s => s.events || []);
  const loadEvents = useWorkspaceStore(s => s.loadEvents);
  const loadTemporalPatterns = useWorkspaceStore(s => s.loadTemporalPatterns);
  const temporalPatterns = useWorkspaceStore(s => s.temporalPatterns || []);
  const setEditingState = useWorkspaceStore(s => s.setEditingState);
  const setAssetFilters = useWorkspaceStore(s => s.setAssetFilters);
  const assetFilters = useWorkspaceStore(s => s.assetFilters);

  // حالة البيانات الموحدة من ERP-GIS
  const [unifiedData, setUnifiedData] = useState<any>(null);
  const [loadingUnified, setLoadingUnified] = useState(false);

  useEffect(() => {
    loadProjects();
    setEditingState('idle'); // Ensure no editing
    if(loadEvents) loadEvents();
    if(loadTemporalPatterns) loadTemporalPatterns();
    
    // تحميل البيانات الموحدة من ERP-GIS
    loadUnifiedSpatialData();
  }, [loadProjects, setEditingState, loadEvents, loadTemporalPatterns]);

  const loadUnifiedSpatialData = async () => {
    setLoadingUnified(true);
    try {
      const data = await getCommandCenterUnifiedGeoJSON();
      setUnifiedData(data);
      console.log('✅ تم تحميل البيانات الموحدة ERP-GIS:', data.metadata);
    } catch (error) {
      console.error('⚠️ فشل تحميل البيانات الموحدة:', error);
    } finally {
      setLoadingUnified(false);
    }
  };

  useEffect(() => {
    if (activeProjectId) {
      loadLayers(activeProjectId);
      loadAssets(activeProjectId);
    }
  }, [activeProjectId, loadLayers, loadAssets]);

  const activeProject = projects.find(p => p.id === activeProjectId);

  // Statistics Calculation
  const stats = useMemo(() => {
    // دمج البيانات من workspace و unified ERP-GIS
    const allFeatures = [...features];
    if (unifiedData?.features) {
      allFeatures.push(...unifiedData.features);
    }
    
    const total_assets = allFeatures.length;
    let pipelines = 0;
    let pump_stations = 0;
    let valves = 0;
    let sensors = 0;
    let inactive_assets = 0;
    let low_health = 0;
    let total_health = 0;

    allFeatures.forEach(f => {
      const props = f.properties;
      total_health += props?.health_score || 0;
      
      if (props?.status === 'Inactive') inactive_assets++;
      if (props?.health_score < 40) low_health++;

      const type = props?.asset_type?.toLowerCase() || '';
      if (type.includes('pipeline') || type.includes('خط') || type === 'خط أنابيب' || props?.asset_type === 'Pipeline') pipelines++;
      else if (type.includes('pump') || type.includes('مضخ') || props?.asset_type === 'Pump Station') pump_stations++;
      else if (type.includes('valve') || type.includes('صمام') || props?.asset_type === 'Valve') valves++;
      else if (type.includes('sensor') || type.includes('حساس') || props?.asset_type === 'Sensor') sensors++;
    });

    const system_health_score = total_assets ? Math.round(total_health / total_assets) : 0;
    const maintenance_required = allFeatures.filter(f => f.properties?.status === 'Maintenance').length;
    
    // Water flow estimate, decorative value based on asset types
    const water_flow_estimate = Math.round(pipelines * 150 + pump_stations * 500); 

    return {
      total_assets,
      pipelines,
      pump_stations,
      valves,
      sensors,
      inactive_assets,
      low_health,
      system_health_score,
      maintenance_required,
      water_flow_estimate,
      erp_gis_assets: unifiedData?.metadata?.total_assets || 0,
      erp_gis_work_orders: unifiedData?.metadata?.total_work_orders || 0,
      erp_gis_projects: unifiedData?.metadata?.total_projects || 0,
      erp_gis_events: unifiedData?.metadata?.total_events || 0
    };
  }, [features, unifiedData]);

  return (
    <div className="flex h-[calc(100vh-80px)] w-full bg-slate-950 text-slate-200 overflow-hidden" dir="rtl">
      {/* Sidebar Panel */}
      <div className="w-1/4 min-w-[320px] max-w-[400px] bg-slate-900 border-l border-slate-800 flex flex-col overflow-y-auto">
        
        {/* Project Overview */}
        <div className="p-5 border-b border-slate-800">
          <h2 className="text-xl font-bold mb-4 text-cyan-400 flex items-center">
            <svg className="w-5 h-5 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"></path></svg>
            مركز التحكم والعمليات
          </h2>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span className="text-slate-400">المشروع:</span>
              <span className="font-semibold text-slate-100">{activeProject?.name || '---'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">المنظمة:</span>
              <span className="font-semibold text-slate-100">{activeProject?.organization || '---'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">تاريخ البدء:</span>
              <span className="font-semibold text-slate-100">{activeProject?.start_date || '---'}</span>
            </div>
            <div className="flex justify-between mt-2 pt-2 border-t border-slate-800/50">
              <span className="text-slate-400">عدد الطبقات الحية:</span>
              <span className="font-bold text-blue-400">{layers.length}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">إجمالي الأصول الجغرافية:</span>
              <span className="font-bold text-emerald-400">{stats.total_assets}</span>
            </div>
          </div>
        </div>

        {/* Asset Statistics Panel */}
        <div className="p-5 border-b border-slate-800">
          <h3 className="text-md font-bold mb-4 text-slate-300">إحصاءات الأصول</h3>
          <div className="grid grid-cols-2 gap-3 mb-4">
             <div className="bg-slate-800/80 p-3 rounded-lg border border-slate-700/50 hover:border-slate-600 transition-colors">
               <div className="text-xs text-slate-400 mb-1">خطوط الأنابيب</div>
               <div className="text-2xl font-bold text-blue-400">{stats.pipelines}</div>
             </div>
             <div className="bg-slate-800/80 p-3 rounded-lg border border-slate-700/50 hover:border-slate-600 transition-colors">
               <div className="text-xs text-slate-400 mb-1">محطات الضخ</div>
               <div className="text-2xl font-bold text-emerald-400">{stats.pump_stations}</div>
             </div>
             <div className="bg-slate-800/80 p-3 rounded-lg border border-slate-700/50 hover:border-slate-600 transition-colors">
               <div className="text-xs text-slate-400 mb-1">الصمامات</div>
               <div className="text-2xl font-bold text-orange-400">{stats.valves}</div>
             </div>
             <div className="bg-slate-800/80 p-3 rounded-lg border border-slate-700/50 hover:border-slate-600 transition-colors">
               <div className="text-xs text-slate-400 mb-1">المستشعرات</div>
               <div className="text-2xl font-bold text-purple-400">{stats.sensors}</div>
             </div>
          </div>
          <div className="space-y-2 text-sm">
             <div className="flex justify-between items-center bg-slate-800/50 p-2.5 rounded-md">
               <span className="text-slate-400">الأصول غير النشطة (خارج الخدمة):</span>
               <span className="font-bold text-slate-300 text-lg">{stats.inactive_assets}</span>
             </div>
             <div className="flex justify-between items-center bg-red-900/20 p-2.5 rounded-md border border-red-900/50">
               <span className="text-red-400">أصول ذات صحة متدنية {'(< 40)'}:</span>
               <span className="font-bold text-red-500 text-lg">{stats.low_health}</span>
             </div>
          </div>
        </div>

        {/* Operational Indicators */}
        <div className="p-5 border-b border-slate-800 flex-1">
          <h3 className="text-md font-bold mb-4 text-slate-300">المؤشرات التشغيلية الحية</h3>
          
          <div className="mb-6 bg-slate-800/50 p-4 rounded-lg">
            <div className="flex justify-between text-sm mb-2">
              <span className="text-slate-300 font-semibold">مؤشر صحة الشبكة الكلي:</span>
              <span className={`font-bold font-mono text-lg ${stats.system_health_score < 50 ? 'text-red-400' : stats.system_health_score < 80 ? 'text-yellow-400' : 'text-emerald-400'}`}>
                {stats.system_health_score}%
              </span>
            </div>
            <div className="w-full bg-slate-900 rounded-full h-3 border border-slate-700">
              <div className={`h-full rounded-full transition-all duration-1000 ${stats.system_health_score < 50 ? 'bg-red-500' : stats.system_health_score < 80 ? 'bg-yellow-500' : 'bg-emerald-500 shadow-[0_0_10px_rgba(16,185,129,0.5)]'}`} style={{ width: `${stats.system_health_score}%` }}></div>
            </div>
          </div>

          <div className="space-y-3 text-sm">
            <div className="flex justify-between items-center p-3 bg-slate-800/50 border border-slate-700/50 rounded-lg">
               <span className="text-slate-300">التنبيهات النشطة:</span>
               <div className="flex items-center">
                 {stats.low_health > 0 && <span className="animate-pulse w-2 h-2 bg-red-500 rounded-full ml-2"></span>}
                 <span className={`${stats.low_health > 0 ? 'text-red-400 font-bold' : 'text-slate-400'}`}>{stats.low_health} تنبيه مائل</span>
               </div>
            </div>
            <div className="flex justify-between items-center p-3 bg-slate-800/50 border border-slate-700/50 rounded-lg">
               <span className="text-slate-300">أصول تتطلب صيانة مجدولة:</span>
               <span className="text-yellow-500 font-bold text-lg">{stats.maintenance_required}</span>
            </div>
            <div className="flex justify-between items-center p-3 bg-slate-800/50 border border-slate-700/50 rounded-lg">
               <span className="text-slate-300">التقدير الحي للتدفق:</span>
               <span className="text-cyan-400 font-bold font-mono text-lg">{stats.water_flow_estimate.toLocaleString()} <span className="text-xs text-cyan-500 ml-1">m³/h</span></span>
            </div>
          </div>
        </div>

        {/* ERP-GIS Integration Panel */}
        {unifiedData && (
          <div className="p-5 border-b border-slate-800">
            <h3 className="text-md font-bold mb-4 text-slate-300 flex items-center">
              <svg className="w-5 h-5 ml-2 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7"></path></svg>
              بيانات ERP-GIS الموحدة
            </h3>
            <div className="grid grid-cols-2 gap-3">
              <div className="bg-blue-900/20 p-3 rounded-lg border border-blue-800/50">
                <div className="text-xs text-blue-300 mb-1">الأصول ERP</div>
                <div className="text-xl font-bold text-blue-400">{stats.erp_gis_assets}</div>
              </div>
              <div className="bg-green-900/20 p-3 rounded-lg border border-green-800/50">
                <div className="text-xs text-green-300 mb-1">أوامر العمل</div>
                <div className="text-xl font-bold text-green-400">{stats.erp_gis_work_orders}</div>
              </div>
              <div className="bg-purple-900/20 p-3 rounded-lg border border-purple-800/50">
                <div className="text-xs text-purple-300 mb-1">المشاريع</div>
                <div className="text-xl font-bold text-purple-400">{stats.erp_gis_projects}</div>
              </div>
              <div className="bg-orange-900/20 p-3 rounded-lg border border-orange-800/50">
                <div className="text-xs text-orange-300 mb-1">الأحداث</div>
                <div className="text-xl font-bold text-orange-400">{stats.erp_gis_events}</div>
              </div>
            </div>
            <div className="mt-3 text-xs text-slate-500 text-center">
              {loadingUnified ? 'جاري التحميل...' : '✓ متصل بنظام ERP-GIS'}
            </div>
          </div>
        )}

        
        
        {/* Asset Trends / Temporal Analysis Panel */}
        <div className="p-5 border-b border-slate-800 bg-slate-900/40">
          <h3 className="text-md font-bold mb-4 text-slate-300 flex items-center">
             <svg className="w-5 h-5 ml-2 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M7 12l3-3 3 3 4-4M8 21l4-4 4 4M3 4h18M4 4h16v12a1 1 0 01-1 1H5a1 1 0 01-1-1V4z"></path></svg>
             تحليل الاتجاهات الزمنية
          </h3>
          {temporalPatterns.length === 0 ? (
             <div className="text-xs text-slate-500 text-center py-2">جاري جمع البيانات التاريخية...</div>
          ) : (
            <div className="space-y-3">
              {temporalPatterns.slice(0, 5).map((pattern, idx) => {
                let badgeColor = 'bg-slate-700 text-slate-300';
                let patternName = pattern.analysis_type;
                if (pattern.analysis_type === 'DEGRADING_ASSET') { badgeColor = 'bg-orange-900/60 text-orange-400 border border-orange-800'; patternName = 'تدهور مستمر';  }
                if (pattern.analysis_type === 'RECURRING_FAILURE_PATTERN') { badgeColor = 'bg-red-900/60 text-red-400 border border-red-800'; patternName = 'أعطال متكررة'; }
                if (pattern.analysis_type === 'REGIONAL_RISK_CLUSTER') { badgeColor = 'bg-purple-900/60 text-purple-400 border border-purple-800'; patternName = 'بؤرة خطر إقليمية'; }

                return (
                  <div key={pattern.analysis_id || idx} className="p-3 bg-slate-800/40 rounded-lg flex flex-col">
                    <div className="flex justify-between items-center mb-2">
                       <span className={`text-[10px] font-bold px-2 py-0.5 rounded ${badgeColor}`}>
                         {patternName}
                       </span>
                       <span className="text-[10px] text-slate-500">ثقة: {pattern.confidence_score}%</span>
                    </div>
                    <span className="text-xs text-slate-300 mb-1">{pattern.detected_pattern}</span>
                    <span className="text-[10px] text-slate-500 font-mono">Asset: {pattern.asset_id.substring(0,8)}</span>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Active Alerts Panel */}
        <div className="p-5 border-b border-slate-800 flex-1 overflow-y-auto">
          <h3 className="text-md font-bold mb-4 text-slate-300 flex items-center">
             <span className="w-2 h-2 bg-red-500 rounded-full animate-pulse mr-2 ml-2"></span>
             طوارئ وتنبيهات حية
          </h3>
          {events.length === 0 ? (
            <div className="text-sm text-slate-500 text-center py-4 bg-slate-900/50 rounded border border-slate-800/50">لا توجد تنبيهات نشطة حالياً</div>
          ) : (
            <div className="space-y-3">
              {events.map((ev, idx) => (
                <div key={ev.event_id || idx} className={`p-3 rounded-md border ${ev.severity === 'critical' ? 'bg-red-900/20 border-red-900/50' : 'bg-yellow-900/20 border-yellow-900/50'}`}>
                   <div className="flex justify-between items-start mb-1">
                     <span className={`text-xs font-bold px-2 py-0.5 rounded ${ev.severity === 'critical' ? 'bg-red-900 text-red-300' : 'bg-yellow-900 text-yellow-300'}`}>
                       {ev.event_type}
                     </span>
                     <span className="text-[10px] text-slate-500">{new Date(ev.timestamp).toLocaleTimeString('ar-LY')}</span>
                   </div>
                   <p className="text-sm text-slate-300 mt-2">{ev.description}</p>
                   <p className="text-xs text-slate-500 mt-1">Asset ID: {ev.asset_id.substring(0,8)}...</p>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Risk Visualization Toggle */}
        <div className="p-5 bg-slate-900/80 mt-auto">
            <label className="flex items-center space-x-3 space-x-reverse cursor-pointer group">
              <input 
                type="checkbox" 
                className="form-checkbox h-5 w-5 text-red-500 rounded border-slate-600 bg-slate-800 focus:ring-red-500 focus:ring-offset-slate-900"
                checked={assetFilters.highlightLowHealth}
                onChange={(e) => setAssetFilters({ highlightLowHealth: e.target.checked })}
              />
              <span className="text-sm font-semibold text-red-400 group-hover:text-red-300 transition-colors flex items-center">
                <svg className="w-4 h-4 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path></svg>
                تسليط الضوء على الأصول ذات مخاطر الانهيار
              </span>
            </label>
            <p className="text-xs text-slate-500 mt-2 mr-8">
              يعمل على إظهار الأصول التي يقل مؤشر صحتها عن 40 بنبض أحمر داكن على الخريطة لتسهيل التعرف عليها بصرياً.
            </p>
        </div>
      </div>

      {/* Map View */}
      <div className="flex-1 relative bg-black" dir="ltr">
         <MapCanvas isMonitoringMode={true} />
         
         {/* Overlay Enforcers to visually communicate Read-Only mode */}
         <div className="absolute top-4 left-4 z-10 bg-black/60 backdrop-blur-md px-4 py-2 rounded border border-cyan-900/50 pointer-events-none shadow-lg flex items-center">
           <span className="relative flex h-3 w-3 mr-3 mt-0.5">
             <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyan-400 opacity-75"></span>
             <span className="relative inline-flex rounded-full h-3 w-3 bg-cyan-500"></span>
           </span>
           <span className="text-cyan-400 font-bold text-sm tracking-[0.2em]">LIVE MONITORING</span>
         </div>
         
         <div className="absolute top-20 left-4 z-10 bg-black/60 backdrop-blur-md px-3 py-1.5 rounded border border-slate-800/80 pointer-events-none">
           <span className="text-slate-400 text-xs font-mono">EDITING DISABLED</span>
         </div>
      </div>
    </div>
  );
}
