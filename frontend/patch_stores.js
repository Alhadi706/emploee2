const fs = require('fs');
let pStore = '/home/alhadi/digital-dashboard/store/projectStore.ts';
let lStore = '/home/alhadi/digital-dashboard/store/layerStore.ts';

// Patch projectStore
let pContent = fs.readFileSync(pStore, 'utf8');
pContent = pContent.replace(
    'export interface Project {\n  id: string;\n  name: string;\n  description: string;\n  owner: string;\n  created_at: string;\n}',
    'export interface Project {\n  id: string;\n  name: string;\n  description: string;\n  owner: string;\n  organization?: string;\n  start_date?: string;\n  created_at: string;\n}'
);

pContent = pContent.replace(
    "id: 'proj-1',\n      name: 'المشروع الأساسي',\n      description: 'مشروع تجريبي لاستعراض النظام',\n      owner: 'مهندس النظام',\n      created_at: new Date().toISOString()",
    "id: 'proj-1',\n      name: 'المشروع الأساسي',\n      description: 'مشروع تجريبي لاستعراض النظام',\n      owner: 'مهندس النظام',\n      organization: 'Department',\n      start_date: '2026-01-01',\n      created_at: new Date().toISOString()"
);

fs.writeFileSync(pStore, pContent);

// Patch layerStore
let lContent = fs.readFileSync(lStore, 'utf8');
lContent = lContent.replace(
    'export interface BaseLayer {\n  id: string;\n  projectId: string;\n  name: string;\n  description: string;\n  owner_name: string;\n  owner_email: string;\n  owner_phone: string;\n  department: string;\n  group: string;\n  visible: boolean;\n  color: string;\n  featureCount: number;\n}',
    'export interface BaseLayer {\n  id: string;\n  projectId: string;\n  name: string;\n  layer_type?: string;\n  description: string;\n  owner_name: string;\n  owner_email: string;\n  owner_phone: string;\n  department: string;\n  group: string;\n  visible: boolean;\n  color: string;\n  featureCount: number;\n}'
);

lContent = lContent.replace(
    "color: '#3b82f6', visible: true}).then(r => id = r.id).catch(console.error);",
    "layer_type: layerData.layer_type, owner_email: layerData.owner_email, owner_phone: layerData.owner_phone, color: '#3b82f6', visible: true}).then(r => id = r.id).catch(console.error);"
);

// We need to fix the LayerState interface:
lContent = lContent.replace(
    "addLayer: (layer: Omit<BaseLayer, 'id' | 'featureCount' | 'visible' | 'color' \n| 'group'>) => void;",
    "addLayer: (layer: Omit<BaseLayer, 'id' | 'featureCount' | 'visible' | 'color' | 'group'>) => void;"
);


fs.writeFileSync(lStore, lContent);
console.log("Patched stores!");
