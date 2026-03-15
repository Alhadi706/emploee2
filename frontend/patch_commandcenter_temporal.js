const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/app/dashboard/gis-sovereignty/command-center/page.tsx';
let content = fs.readFileSync(file, 'utf8');

if (!content.includes('temporalPatterns = useWorkspaceStore')) {
    // 1. Hook injections
    content = content.replace(
        'const loadEvents = useWorkspaceStore(s => s.loadEvents);',
        'const loadEvents = useWorkspaceStore(s => s.loadEvents);\n  const loadTemporalPatterns = useWorkspaceStore(s => s.loadTemporalPatterns);\n  const temporalPatterns = useWorkspaceStore(s => s.temporalPatterns || []);'
    );

    // 2. useEffect injection
    content = content.replace(
        'if(loadEvents) loadEvents();',
        'if(loadEvents) loadEvents();\n    if(loadTemporalPatterns) loadTemporalPatterns();'
    );
    // ensure useEffect array dependencies are correct
    content = content.replace(
        '[loadProjects, setEditingState, loadEvents]',
        '[loadProjects, setEditingState, loadEvents, loadTemporalPatterns]'
    );

    // 3. UI Panel injection
    let trendsSection = `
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
                       <span className={\`text-[10px] font-bold px-2 py-0.5 rounded \${badgeColor}\`}>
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
`;

    // Insert just before Risk Visualization Toggle or Active Alerts Panel
    content = content.replace(
        '{/* Active Alerts Panel */}',
        trendsSection + '\n        {/* Active Alerts Panel */}'
    );

    fs.writeFileSync(file, content);
    console.log("Patched command center with temporal patterns");
} else {
    console.log("Already patched command center.");
}
