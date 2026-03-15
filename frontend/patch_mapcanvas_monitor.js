const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/app/dashboard/gis-sovereignty/engineering-workspace/components/MapCanvas.tsx';
let content = fs.readFileSync(file, 'utf8');

// 1. Add props to MapCanvas
if (!content.includes('isMonitoringMode?')) {
    content = content.replace(
        'export default function MapCanvas() {',
        'export default function MapCanvas({ isMonitoringMode = false }: { isMonitoringMode?: boolean }) {'
    );

    // 2. Add events to store destructuring
    content = content.replace(
        'const { editingState, addFeature, deleteFeature, setSelectedFeature, features } = useWorkspaceStore();',
        'const { editingState, addFeature, deleteFeature, setSelectedFeature, features, events } = useWorkspaceStore();'
    );

    // 3. Instead of HTML overlays, let's inject a render interval if isMonitoringMode is true
    // Or just a useEffect that creates an animated overlay
    let effectInjection = `
  // Blinking Critical Overlays
  useEffect(() => {
    if (!isMonitoringMode || !mapInstance.current) return;
    const map = mapInstance.current;
    
    // Clear old monitoring overlays
    const overlaysToRemove = [];
    map.getOverlays().forEach(o => {
      if (o.get('isCriticalOverlay')) overlaysToRemove.push(o);
    });
    overlaysToRemove.forEach(o => map.removeOverlay(o));

    const criticalEvents = events?.filter(e => e.event_type === 'CRITICAL_ASSET_RISK' && !e.resolved) || [];
    const criticalAssetIds = criticalEvents.map(e => e.asset_id);

    const format = new GeoJSON();
    features.forEach(f => {
      if (criticalAssetIds.includes(f.properties?.asset_id)) {
        const geom = format.readGeometry(f.geometry, { dataProjection: 'EPSG:4326', featureProjection: 'EPSG:3857' });
        // get center or closest point
        let coord;
        if (geom.getType() === 'Point') {
          coord = geom.getCoordinates();
        } else {
          coord = geom.getExtent() ? [ (geom.getExtent()[0] + geom.getExtent()[2])/2, (geom.getExtent()[1] + geom.getExtent()[3])/2 ] : null;
        }

        if (coord) {
          const el = document.createElement('div');
          el.className = 'w-6 h-6 bg-red-600 rounded-full animate-ping opacity-75';
          el.style.border = '2px solid red';
          const overlay = new Overlay({
            position: coord,
            positioning: 'center-center',
            element: el,
            stopEvent: false
          });
          overlay.set('isCriticalOverlay', true);
          map.addOverlay(overlay);
        }
      }
    });

  }, [isMonitoringMode, events, features]);
`;

    content = content.replace('// Init Map', effectInjection + '\n  // Init Map');
    fs.writeFileSync(file, content);
    console.log("Patched MapCanvas.tsx for monitoring");
} else {
    console.log("Already patched MapCanvas.tsx.");
}
