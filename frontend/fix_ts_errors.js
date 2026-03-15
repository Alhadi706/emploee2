const fs = require('fs');

// 1. Fix LeftPanel.tsx
const leftPanelPath = './app/dashboard/gis-sovereignty/engineering-workspace/components/LeftPanel.tsx';
let leftPanel = fs.readFileSync(leftPanelPath, 'utf8');

leftPanel = leftPanel.replace(
  /onChange=\{\(e\) => setActiveLayer\(''\) \|\| setActiveProject\(e\.target\.value\)\}/g,
  `onChange={(e) => { setActiveLayer(''); setActiveProject(e.target.value); }}`
);
fs.writeFileSync(leftPanelPath, leftPanel);

// 2. Fix RightPanel.tsx
const rightPanelPath = './app/dashboard/gis-sovereignty/engineering-workspace/components/RightPanel.tsx';
let rightPanel = fs.readFileSync(rightPanelPath, 'utf8');

rightPanel = rightPanel.replace(
  /value=\{selectedFeature\.properties\.name \|\| ''\}/g,
  `value={selectedFeature.properties.asset_name || ''}`
);
rightPanel = rightPanel.replace(
  /handlePropertyChange\('name',/g,
  `handlePropertyChange('asset_name',`
);
rightPanel = rightPanel.replace(
    /<option value="Communication Node">Communication Node \(نقطة اتصال\)<\/option>\n\s*<\/select>\n\s*<\/div>/g,
    `<option value="Communication Node">Communication Node (نقطة اتصال)</option>
                      <option value="Well">Well (بئر)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">الحالة التشغيلية</label>
                    <select value={selectedFeature.properties.status || 'Active'} onChange={(e) => handlePropertyChange('status', e.target.value)} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white">
                      <option value="Active">Active</option>
                      <option value="Inactive">Inactive</option>
                      <option value="Maintenance">Maintenance</option>
                      <option value="Planned">Planned</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">نقاط الصحة</label>
                    <input type="number" min="0" max="100" value={selectedFeature.properties.health_score || 100} onChange={(e) => handlePropertyChange('health_score', parseInt(e.target.value))} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white" />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">تاريخ التركيب</label>
                    <input type="date" value={selectedFeature.properties.installation_date || ''} onChange={(e) => handlePropertyChange('installation_date', e.target.value)} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white" />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">القسم المالك</label>
                    <input type="text" value={selectedFeature.properties.department_owner || ''} onChange={(e) => handlePropertyChange('department_owner', e.target.value)} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white" />
                  </div>`
);
fs.writeFileSync(rightPanelPath, rightPanel);

// 3. Fix MapCanvas.tsx
const mapCanvasPath = './app/dashboard/gis-sovereignty/engineering-workspace/components/MapCanvas.tsx';
let mapCanvas = fs.readFileSync(mapCanvasPath, 'utf8');

// Fix: Argument of type '(Feature<Geometry... is not assignable to type 'Feature[]
// olFeatures mapping returned an array of features or single features but we used flatMap maybe? Let's check mapCanvas again. Let's rewrite vectorSource.current.addFeatures() part.
mapCanvas = mapCanvas.replace(
  /vectorSource\.current\.addFeatures\(olFeatures\);/g,
  `vectorSource.current.addFeatures(olFeatures.flat());`
);

// Fix: Property 'coordinate' does not exist on type 'DrawEvent'. Wait, evt doesn't have coordinate, the feature geometry might. Wait, measure tooltip coordinate is usually derived from geometry or drawn string.
mapCanvas = mapCanvas.replace(
  /let tooltipCoord = evt\.coordinate;/g,
  `let tooltipCoord = evt.feature.getGeometry().getLastCoordinate();`
);

// Fix TS2353: Object literal may only specify known properties, and 'id' does not exist in type 'InfrastructureAsset'.
// Wait, mapCanvas has adding new feature.
mapCanvas = mapCanvas.replace(
  /properties: \{\n\s*id: id,\n\s*asset_type: 'Pipeline',/g,
  `properties: {\n                asset_id: id,\n                asset_type: 'Pipeline',`
);
mapCanvas = mapCanvas.replace(
  /properties: \{\n\s*id: id,\n\s*asset_type: 'Reservoir',/g,
  `properties: {\n                asset_id: id,\n                asset_type: 'Reservoir',`
);
mapCanvas = mapCanvas.replace(
  /properties: \{\n\s*id: id,\n\s*asset_type: 'Pump Station',/g,
  `properties: {\n                asset_id: id,\n                asset_type: 'Pump Station',`
);

fs.writeFileSync(mapCanvasPath, mapCanvas);

