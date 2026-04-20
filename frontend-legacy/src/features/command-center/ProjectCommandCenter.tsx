import React, { useRef, useState, useCallback } from 'react';
import TopBar from '../../components/navigation/TopBar';
import LayerManager from './components/LayerManager';
import MapCanvas, { MapCanvasHandle } from './components/MapCanvas';
import AIAssistant from './components/AIAssistant';
import OperationalDashboard from './components/OperationalDashboard';
import IntelligenceReportPanel from './components/IntelligenceReportPanel';
import { useCorridorAnalysis } from './hooks/useCorridorAnalysis';
import type { LeakCandidate } from '../../lib/api';
import { Scan, X, Loader2 } from 'lucide-react';

// Default MMR corridor for quick demo — operator can replace with actual geometry
const DEFAULT_CORRIDOR: [number, number][] = [
  [13.15, 27.05],
  [13.30, 27.10],
  [13.45, 27.15],
];

export default function ProjectCommandCenter() {
  const mapRef   = useRef<MapCanvasHandle>(null);
  const analysis = useCorridorAnalysis();

  const [showPanel,   setShowPanel]   = useState(false);
  const [showHeatmap, setShowHeatmap] = useState(false);

  // Auto-open panel and load map features when candidates arrive
  const prevCandidateCount = useRef(0);
  React.useEffect(() => {
    const cands = analysis.candidates;
    if (cands.length > 0 && cands.length !== prevCandidateCount.current) {
      prevCandidateCount.current = cands.length;
      mapRef.current?.loadCandidates(cands);
      if (analysis.status === 'completed' || analysis.status === 'running') {
        setShowPanel(true);
      }
    }
  }, [analysis.candidates, analysis.status]);

  // Start analysis
  const handleAnalyze = useCallback(async () => {
    setShowPanel(true);
    mapRef.current?.clearCandidates();
    prevCandidateCount.current = 0;
    await analysis.run(DEFAULT_CORRIDOR, { bufferM: 500, yearFrom: 2019, yearTo: 2024 });
  }, [analysis]);

  // Close panel
  const handleClose = useCallback(() => {
    setShowPanel(false);
    analysis.reset();
    mapRef.current?.clearCandidates();
    prevCandidateCount.current = 0;
  }, [analysis]);

  // Fly to candidate when selected in panel
  const handleSelectCandidate = useCallback((_id: string, cand: LeakCandidate) => {
    mapRef.current?.panToCandidate(cand);
  }, []);

  // Layer toggle from LayerManager
  const handleLayerToggle = useCallback((layerId: string, active: boolean) => {
    if (layerId === 'hydraulic_heatmap') {
      setShowHeatmap(active);
      mapRef.current?.setHeatmapVisible(active);
    }
  }, []);

  const isRunning = analysis.status === 'submitting' || analysis.status === 'running';

  return (
    <div className="flex flex-col w-screen h-screen bg-slate-950 text-slate-200 overflow-hidden font-sans">

      {/* 1. TOP BAR */}
      <TopBar />

      <div className="flex flex-1 overflow-hidden relative">

        {/* 2. LEFT PANEL — Layer Manager */}
        <LayerManager onLayerToggle={handleLayerToggle} />

        {/* 3. CENTER — Map + Analyze Button */}
        <main className="flex-1 relative flex flex-col min-w-0">
          <div className="flex-1 relative">
            <MapCanvas ref={mapRef} showHeatmap={showHeatmap} />

            {/* ── Analyze Corridor Button (MNT-S13.8) ── */}
            <div className="absolute top-4 left-1/2 -translate-x-1/2 z-[500] flex items-center gap-2">
              {!isRunning ? (
                <button
                  onClick={handleAnalyze}
                  className="flex items-center gap-2 bg-cyan-600 hover:bg-cyan-500 active:bg-cyan-700
                             text-white font-semibold text-sm px-5 py-2.5 rounded-lg shadow-xl
                             shadow-cyan-900/50 transition-all duration-150 border border-cyan-400/30"
                >
                  <Scan className="w-4 h-4" />
                  تحليل الممر
                </button>
              ) : (
                <div className="flex items-center gap-3 bg-slate-900/90 border border-cyan-600/50
                                backdrop-blur-md rounded-lg px-4 py-2 shadow-xl">
                  <Loader2 className="w-4 h-4 text-cyan-400 animate-spin" />
                  <div className="text-right" dir="rtl">
                    <p className="text-xs text-white font-semibold leading-tight">
                      {analysis.messageAr || 'جارٍ التحليل…'}
                    </p>
                    <p className="text-[10px] text-slate-400">
                      رقعة {analysis.currentPatch}/{analysis.totalPatches}
                    </p>
                  </div>
                  {/* Progress mini-bar */}
                  <div className="w-24 h-1 bg-slate-700 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-cyan-500 transition-all duration-700"
                      style={{ width: `${Math.round(analysis.progress * 100)}%` }}
                    />
                  </div>
                  <button
                    onClick={handleClose}
                    className="text-slate-500 hover:text-white transition-colors"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              )}
            </div>

            {/* ── Heatmap legend (when visible) ── */}
            {showHeatmap && (
              <div className="absolute bottom-24 left-4 z-[500] bg-slate-900/90 backdrop-blur-md
                              border border-slate-700 rounded-lg p-3 text-xs" dir="rtl">
                <p className="text-slate-400 font-semibold mb-2">خريطة الحرارة الهيدروليكية</p>
                {[
                  { color: 'bg-red-600',    label: 'مصدر حرج (شذوذ > 50%)' },
                  { color: 'bg-orange-500', label: 'تسرب عالٍ (> 30%)' },
                  { color: 'bg-yellow-400', label: 'متوسط (> 15%)' },
                  { color: 'bg-sky-500',    label: 'مجرى تدفق (> 5%)' },
                ].map(item => (
                  <div key={item.label} className="flex items-center gap-2 mb-1">
                    <div className={`w-3 h-3 rounded-full ${item.color}`} />
                    <span className="text-slate-300">{item.label}</span>
                  </div>
                ))}
                <div className="mt-2 pt-2 border-t border-slate-700 text-slate-500 text-[10px]">
                  <span className="text-cyan-300 font-semibold">⚡ صمام</span>
                  {' '}·{' '}
                  <span className="text-red-400 font-semibold">● أنبوب</span>
                </div>
              </div>
            )}
          </div>

          <OperationalDashboard className="absolute bottom-0 left-0 right-0" />
        </main>

        {/* 4. RIGHT PANEL — Intelligence Report (MNT-S13.8) or AI Assistant */}
        {showPanel ? (
          <IntelligenceReportPanel
            candidates={analysis.candidates}
            messageAr={analysis.messageAr}
            progress={analysis.progress}
            phase={analysis.phase}
            totalPatches={analysis.totalPatches}
            currentPatch={analysis.currentPatch}
            onClose={handleClose}
            onSelectCandidate={handleSelectCandidate}
          />
        ) : (
          <AIAssistant />
        )}

      </div>
    </div>
  );
}