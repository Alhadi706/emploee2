const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/app/dashboard/gis-sovereignty/command-center/page.tsx';
let content = fs.readFileSync(file, 'utf8');

// Render events from store
if (!content.includes('events = useWorkspaceStore')) {
    content = content.replace(
        'const features = useWorkspaceStore(s => s.features);',
        'const features = useWorkspaceStore(s => s.features);\n  const events = useWorkspaceStore(s => s.events || []);\n  const loadEvents = useWorkspaceStore(s => s.loadEvents);'
    );
    
    // add loadEvents to the first useEffect
    content = content.replace(
        'setEditingState(\'idle\'); // Ensure no editing\n  }, [loadProjects, setEditingState]);',
        'setEditingState(\'idle\'); // Ensure no editing\n    if(loadEvents) loadEvents();\n  }, [loadProjects, setEditingState, loadEvents]);'
    );

    // Pass isMonitoringMode
    content = content.replace(
        '<MapCanvas />',
        '<MapCanvas isMonitoringMode={true} />'
    );

    // Add UI for Active Alerts
    let eventsSection = `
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
                <div key={ev.event_id || idx} className={\`p-3 rounded-md border \${ev.severity === 'critical' ? 'bg-red-900/20 border-red-900/50' : 'bg-yellow-900/20 border-yellow-900/50'}\`}>
                   <div className="flex justify-between items-start mb-1">
                     <span className={\`text-xs font-bold px-2 py-0.5 rounded \${ev.severity === 'critical' ? 'bg-red-900 text-red-300' : 'bg-yellow-900 text-yellow-300'}\`}>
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
`;
    // Insert just before Risk Visualization Toggle
    content = content.replace(
        '{/* Risk Visualization Toggle */}',
        eventsSection + '\n        {/* Risk Visualization Toggle */}'
    );
    
    fs.writeFileSync(file, content);
    console.log("Patched command-center/page.tsx");
} else {
    console.log("Already patched command-center/page.tsx.");
}
