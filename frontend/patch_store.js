const fs = require('fs');
const fp = '/home/alhadi/digital-dashboard/store/workspaceStore.ts';
let code = fs.readFileSync(fp, 'utf8');

if (!code.includes('loadAssets: async (projectId: string) => {')) {
    code = code.replace(
      'setSelectedFeature: (id) => set({ selectedFeatureId: id })',
      `setSelectedFeature: (id) => set({ selectedFeatureId: id }),\n  loadAssets: async (projectId: string) => {\n    try {\n      const assets = await workspaceApi.getAssets(projectId);\n      set({ features: assets });\n    } catch(e) { console.error('Failed to load assets', e) }\n  }`
    );
    fs.writeFileSync(fp, code, 'utf8');
    console.log('Fixed loadAssets');
} else {
    console.log('loadAssets already present');
}
