const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/app/dashboard/gis-sovereignty/engineering-workspace/components/TopBar.tsx';
let content = fs.readFileSync(file, 'utf8');

content = content.replace(
    "import { useMapStore } from '@/store/mapStore';",
    "import { useMapStore } from '@/store/mapStore';\nimport { useProjectStore } from '@/store/projectStore';\nimport { useLayerStore } from '@/store/layerStore';"
);

content = content.replace(
    "const [showBaseMapMenu, setShowBaseMapMenu] = React.useState(false);",
    "const [showBaseMapMenu, setShowBaseMapMenu] = React.useState(false);\n  const activeProjectId = useProjectStore(s => s.activeProjectId);\n  const activeLayerId = useLayerStore(s => s.activeLayerId);"
);

let newClickLogic = `
            <button
              key={index}
              onClick={() => {
                if (['line', 'polygon', 'point'].includes(tool.state)) {
                  if (!activeProjectId) {
                    alert('يرجى اختيار أو إنشاء مشروع أولاً قبل البدء بالرسم.');
                    return;
                  }
                  if (!activeLayerId) {
                    alert('يرجى اختيار أو إنشاء طبقة ضمن المشروع الحالي قبل البدء بالرسم.');
                    return;
                  }
                }
                setEditingState(tool.state as any);
              }}
              className={\`p-2 rounded-lg tooltip-trigger flex items-center justify-center transition-all \${
                tool.active
                  ? tool.danger ? 'bg-red-500/20 text-red-400 border border-red-500/50' : 'bg-indigo-500/20 text-indigo-400 border border-indigo-500/50'
                  : 'text-gray-400 hover:text-white hover:bg-gray-800 border border-transparent'
              } \${(!activeProjectId || !activeLayerId) && ['line', 'polygon', 'point'].includes(tool.state) ? 'opacity-50 cursor-not-allowed' : ''}\`}
            >
`;

let oldClickLogic = `            <button
              key={index}
              onClick={() => setEditingState(tool.state as any)}
              className={\`p-2 rounded-lg tooltip-trigger flex items-center justify-center transition-all \${
                tool.active
                  ? tool.danger ? 'bg-red-500/20 text-red-400 border border-red-500/50' : 'bg-indigo-500/20 text-indigo-400 border border-indigo-500/50'
                  : 'text-gray-400 hover:text-white hover:bg-gray-800 border border-transparent'
              }\`}
            >`;

content = content.replace(oldClickLogic.trim(), newClickLogic.trim());

// Update Satellite text to show new resolution label
content = content.replace("القمر الصناعي (Sentinel-2)", "القمر الصناعي (High-Res)");

fs.writeFileSync(file, content);
console.log("Patched TopBar.tsx");
