import React from 'react';
import TopBar from '../../components/navigation/TopBar';

export default function AnalyticsDashboard() {
  return (
    <div className="flex flex-col w-screen h-screen bg-slate-950 text-slate-200 overflow-hidden font-sans">
      <TopBar />
      <div className="flex-1 flex items-center justify-center">
        <div className="text-center space-y-4">
          <h2 className="text-2xl font-bold text-white tracking-widest uppercase">Analytics Intelligence</h2>
          <p className="text-slate-400">Advanced temporal and predictive modeling environment.</p>
        </div>
      </div>
    </div>
  );
}
