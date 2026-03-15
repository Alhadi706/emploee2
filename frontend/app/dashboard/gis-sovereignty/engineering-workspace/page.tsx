'use client';

import React, { useEffect } from 'react';
import { useProjectStore } from '../../../../store/projectStore';
import { useLayerStore } from '../../../../store/layerStore';
import { useWorkspaceStore } from '../../../../store/workspaceStore';
import dynamic from 'next/dynamic';
import TopBar from './components/TopBar';
import LeftPanel from './components/LeftPanel';
import RightPanel from './components/RightPanel';
import BottomPanel from './components/BottomPanel';

const MapCanvas = dynamic(() => import('./components/MapCanvas'), { ssr: false });

export default function EngineeringWorkspace() {
  const loadProjects = useProjectStore(s => s.loadProjects);
  const activeProjectId = useProjectStore(s => s.activeProjectId);
  const loadLayers = useLayerStore(s => s.loadLayers);
  const loadAssets = useWorkspaceStore(s => s.loadAssets);
  const loadEvents = useWorkspaceStore(s => s.loadEvents);
  const loadTemporalPatterns = useWorkspaceStore(s => s.loadTemporalPatterns);

  useEffect(() => {
    loadProjects();
  }, [loadProjects]);

  useEffect(() => {
    if (activeProjectId) {
      loadLayers(activeProjectId);
      loadAssets(activeProjectId);
      loadEvents();
      loadTemporalPatterns();
    }
  }, [activeProjectId, loadLayers, loadAssets, loadEvents, loadTemporalPatterns]);

  return (
    <div className="flex flex-col h-[calc(100vh-80px)] w-full bg-slate-950 text-slate-200 overflow-hidden relative">
      <TopBar />
      
      <div className="flex flex-1 overflow-hidden relative z-0">
        <LeftPanel />
        
        <main className="flex-1 relative">
          <MapCanvas />
        </main>
        
        <RightPanel />
      </div>
      
      <BottomPanel />
    </div>
  );
}
