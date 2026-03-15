import React from 'react';
import TopBar from '../../components/navigation/TopBar';
import LayerManager from './components/LayerManager';
import MapCanvas from './components/MapCanvas';
import AIAssistant from './components/AIAssistant';
import OperationalDashboard from './components/OperationalDashboard';

export default function ProjectCommandCenter() {
  return (
    <div className="flex flex-col w-screen h-screen bg-slate-950 text-slate-200 overflow-hidden font-sans">
      
      {/* 1. TOP BAR */}
      <TopBar />

      <div className="flex flex-1 overflow-hidden relative">
        
        {/* 2. LEFT PANEL - Layer Manager */}
        <LayerManager />

        {/* 3. CENTER & BOTTOM - Map and Dashboard */}
        <main className="flex-1 relative flex flex-col min-w-0">
          
          {/* Map acts as the background canvas for this section */}
          <div className="flex-1 relative">
            <MapCanvas />
          </div>

          {/* Operational Dashboard over the map at the bottom */}
          <OperationalDashboard className="absolute bottom-0 left-0 right-0" />
        </main>

        {/* 4. RIGHT PANEL - AI Assistant */}
        <AIAssistant />

      </div>
    </div>
  );
}