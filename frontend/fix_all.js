const fs = require('fs');

const leftPanelPath = './app/dashboard/gis-sovereignty/engineering-workspace/components/LeftPanel.tsx';
let leftPanel = fs.readFileSync(leftPanelPath, 'utf8');

if (!leftPanel.includes('setAssetFilters')) {
    leftPanel = leftPanel.replace(
        '  const selectedFeatureId = useWorkspaceStore((state) => state.selectedFeatureId);',
        `  const selectedFeatureId = useWorkspaceStore((state) => state.selectedFeatureId);
  const assetFilters = useWorkspaceStore((state) => state.assetFilters);
  const setAssetFilters = useWorkspaceStore((state) => state.setAssetFilters);`
    );

    // Import FiFilter
    leftPanel = leftPanel.replace(
        'import { FiLayers, FiFolder, FiPlus, FiTrash2, FiEye, FiEyeOff } from \'react-icons/fi\';',
        'import { FiLayers, FiFolder, FiPlus, FiTrash2, FiEye, FiEyeOff, FiFilter } from \'react-icons/fi\';'
    );

    const filterUI = `
        {/* Filters */}
        <div className="p-4 border-b border-slate-800">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider flex items-center gap-2">
              <FiFilter className="w-3 h-3" />
              Asset Filters
            </h3>
          </div>
          <div className="space-y-3">
            <select 
              value={assetFilters.type}
              onChange={(e) => setAssetFilters({ type: e.target.value })}
              className="w-full bg-slate-900 border border-slate-700 text-sm text-gray-300 rounded px-2 py-1.5 focus:border-cyan-500 focus:outline-none"
            >
              <option value="all">All Asset Types</option>
              <option value="Pipeline">Pipeline</option>
              <option value="Pump Station">Pump Station</option>
              <option value="Valve">Valve</option>
              <option value="Sensor">Sensor</option>
              <option value="Reservoir">Reservoir</option>
              <option value="Well">Well</option>
              <option value="Electrical Node">Electrical Node</option>
              <option value="Communication Node">Communication Node</option>
            </select>
            
            <label className="flex items-center gap-2 text-xs text-gray-300">
              <input 
                type="checkbox" 
                checked={assetFilters.hideInactive} 
                onChange={(e) => setAssetFilters({ hideInactive: e.target.checked })}
                className="accent-cyan-500 bg-slate-900 border-slate-700" 
              />
              Hide Inactive Assets
            </label>
            
            <label className="flex items-center gap-2 text-xs text-gray-300">
              <input 
                type="checkbox" 
                checked={assetFilters.highlightLowHealth} 
                onChange={(e) => setAssetFilters({ highlightLowHealth: e.target.checked })}
                className="accent-cyan-500 bg-slate-900 border-slate-700" 
              />
              Highlight Low Health (< 40)
            </label>
          </div>
        </div>
        `;
    
    leftPanel = leftPanel.replace('<div className="flex-1 overflow-y-auto">', '<div className="flex-1 overflow-y-auto">\n' + filterUI);
    fs.writeFileSync(leftPanelPath, leftPanel);
}

// Fix MapCanvas matching
const mapCanvasPath = './app/dashboard/gis-sovereignty/engineering-workspace/components/MapCanvas.tsx';
let mapCanvas = fs.readFileSync(mapCanvasPath, 'utf8');

if (!mapCanvas.includes('assetFilters')) {
    mapCanvas = mapCanvas.replace(
        '  const activeProject = useProjectStore((state) => state.activeProject);',
        `  const activeProject = useProjectStore((state) => state.activeProject);
  const assetFilters = useWorkspaceStore((state) => state.assetFilters);`
    );

    const matchV = mapCanvas.match(/const vectorSource = vectorSourceRef\.current;\n\s+vectorSource\.clear\(\);\n\s+const olFeatures = workspaceFeatures\.map\(\(f\) => \{[\s\S]+?\}\);/m);
    
    if (matchV) {
        mapCanvas = mapCanvas.replace(matchV[0], `const vectorSource = vectorSourceRef.current;
      vectorSource.clear();

      const olFeatures = workspaceFeatures
        .filter((f) => {
          const l = layers.find(layer => layer.id === f.properties?.layerId);
          if (l && !l.visible) return false;

          const props = f.properties;
          if (assetFilters.type !== 'all' && props?.asset_type !== assetFilters.type) return false;
          if (assetFilters.hideInactive && props?.status === 'Inactive') return false;
          // If highlight is checked, we don't hide, we highlight them in styles.
          return true;
        })
        .map((f) => {
          const FeatureConstructor = f.geometry.type === 'Polygon' ? Polygon : f.geometry.type === 'LineString' ? LineString : Point;
          const feature = new Feature({
            geometry: new FeatureConstructor(f.geometry.coordinates)
          });
          feature.setId(f.id);
          const geomType = feature.getGeometry()?.getType();
          
          feature.set('properties', f.properties);
          // Flag low health explicitly to make styling easier
          feature.set('isLowHealth', assetFilters.highlightLowHealth && f.properties?.health_score < 40);
          
          return feature;
        });`);
    }

    fs.writeFileSync(mapCanvasPath, mapCanvas);
}
