import React from 'react';
import TopBar from '../../components/navigation/TopBar';
import WorkspaceLayerManager from './components/WorkspaceLayerManager';
import WorkspaceMap from './components/WorkspaceMap';
import PropertiesPanel from './components/PropertiesPanel';
import StatusPanel from './components/StatusPanel';

export default function EngineeringWorkspace() {
  return (
    <div className="flex flex-col w-screen h-screen bg-slate-950 text-slate-200 overflow-hidden font-sans">
      {/* 1. TOP BAR */}
      <TopBar />

      <div className="flex flex-1 overflow-hidden relative">
        {/* 2. LEFT PANEL - Layer Manager */}
        <WorkspaceLayerManager />

        {/* 3. CENTER MAP CANVAS */}
        <main className="flex-1 relative flex flex-col min-w-0">
          <div className="flex-1 relative">
            <WorkspaceMap />
          </div>
          
          {/* Status Panel at the bottom */}
          <StatusPanel />
        </main>

        {/* 4. RIGHT PANEL - Properties */}
        <PropertiesPanel />
      </div>
    </div>
  );
}
