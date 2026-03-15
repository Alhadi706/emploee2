const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/app/dashboard/gis-sovereignty/engineering-workspace/components/LeftPanel.tsx';
let content = fs.readFileSync(file, 'utf8');

// Update project initial state
content = content.replace(
    "useState({ name: '', description: '', owner: '' });",
    "useState({ name: '', description: '', owner: '', organization: '', start_date: '' });"
);

// Update project reset state
content = content.replace(
    "setNewProjectData({ name: '', description: '', owner: '' });",
    "setNewProjectData({ name: '', description: '', owner: '', organization: '', start_date: '' });"
);

// Update layer initial state
content = content.replace(
    "useState({\n    name: '', description: '', owner_name: '', owner_email: '', owner_phone: '', department: ''\n  });",
    "useState({\n    name: '', layer_type: '', description: '', owner_name: '', owner_email: '', owner_phone: '', department: ''\n  });"
);

// Update layer reset state
content = content.replace(
    "setNewLayerData({ name: '', description: '', owner_name: '', owner_email: '', owner_phone: '', department: '' });",
    "setNewLayerData({ name: '', layer_type: '', description: '', owner_name: '', owner_email: '', owner_phone: '', department: '' });"
);

// We need to inject the new inputs into the rendering:
let addProjectJSX = `
              <input
                type="text"
                placeholder="اسم المشروع *"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2"
                value={newProjectData.name}
                onChange={(e) => setNewProjectData({ ...newProjectData, name: e.target.value })}
                autoFocus
              />
              <input
                type="text"
                placeholder="وصف المشروع"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2"
                value={newProjectData.description}
                onChange={(e) => setNewProjectData({ ...newProjectData, description: e.target.value })}
              />
              <input
                type="text"
                placeholder="المالك"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2"
                value={newProjectData.owner}
                onChange={(e) => setNewProjectData({ ...newProjectData, owner: e.target.value })}
              />
              <input
                type="text"
                placeholder="المنظمة / الجهة"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2"
                value={newProjectData.organization}
                onChange={(e) => setNewProjectData({ ...newProjectData, organization: e.target.value })}
              />
              <input
                type="date"
                placeholder="تاريخ البدء"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-3"
                value={newProjectData.start_date}
                onChange={(e) => setNewProjectData({ ...newProjectData, start_date: e.target.value })}
              />
`;

let oldProjectJSX = `              <input
                type="text"
                placeholder="اسم المشروع *"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2"
                value={newProjectData.name}
                onChange={(e) => setNewProjectData({ ...newProjectData, name: e.target.value })}
                autoFocus
              />
              <textarea
                placeholder="وصف المشروع"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2 h-16 resize-none"
                value={newProjectData.description}
                onChange={(e) => setNewProjectData({ ...newProjectData, description: e.target.value })}
              />
              <input
                type="text"
                placeholder="المالك / المسؤول"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-3"
                value={newProjectData.owner}
                onChange={(e) => setNewProjectData({ ...newProjectData, owner: e.target.value })}
              />`;

content = content.replace(oldProjectJSX, addProjectJSX.trim());

// We need to inject the new inputs into the rendering:
let addLayerJSX = `
              <input
                type="text"
                placeholder="اسم الطبقة *"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2"
                value={newLayerData.name}
                onChange={(e) => setNewLayerData({ ...newLayerData, name: e.target.value })}
                autoFocus
              />
              <select
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2"
                value={newLayerData.layer_type}
                onChange={(e) => setNewLayerData({ ...newLayerData, layer_type: e.target.value })}
              >
                <option value="">-- نوع الطبقة --</option>
                <option value="infrastructure">بنية تحتية</option>
                <option value="zoning">تقسيم مناطق</option>
                <option value="assets">أصول</option>
                <option value="environment">بيئة</option>
              </select>
              <input
                type="text"
                placeholder="الوصف"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2"
                value={newLayerData.description}
                onChange={(e) => setNewLayerData({ ...newLayerData, description: e.target.value })}
              />
              <input
                type="text"
                placeholder="اسم مالك الطبقة"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2"
                value={newLayerData.owner_name}
                onChange={(e) => setNewLayerData({ ...newLayerData, owner_name: e.target.value })}
              />
              <input
                type="email"
                placeholder="البريد الإلكتروني للمالك"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2"
                value={newLayerData.owner_email}
                onChange={(e) => setNewLayerData({ ...newLayerData, owner_email: e.target.value })}
              />
              <input
                type="tel"
                placeholder="رقم هاتف المالك"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2"
                value={newLayerData.owner_phone}
                onChange={(e) => setNewLayerData({ ...newLayerData, owner_phone: e.target.value })}
              />
              <input
                type="text"
                placeholder="الإدارة / القسم"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-3"
                value={newLayerData.department}
                onChange={(e) => setNewLayerData({ ...newLayerData, department: e.target.value })}
              />
`;

let oldLayerJSX = `              <input
                type="text"
                placeholder="اسم الطبقة *"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2"
                value={newLayerData.name}
                onChange={(e) => setNewLayerData({ ...newLayerData, name: e.target.value })}
                autoFocus
              />
              <textarea
                placeholder="وصف الطبقة (اختياري)"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-2 h-16 resize-none"
                value={newLayerData.description}
                onChange={(e) => setNewLayerData({ ...newLayerData, description: e.target.value })}
              />
              <input
                type="text"
                placeholder="القسم / الإدارة"
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500 mb-3"
                value={newLayerData.department}
                onChange={(e) => setNewLayerData({ ...newLayerData, department: e.target.value })}
              />`;

content = content.replace(oldLayerJSX, addLayerJSX.trim());

fs.writeFileSync(file, content);
console.log("Patched LeftPanel.tsx");
