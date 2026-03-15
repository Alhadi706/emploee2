const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/app/dashboard/gis-sovereignty/engineering-workspace/components/MapCanvas.tsx';
let content = fs.readFileSync(file, 'utf8');

// Replace satellite fallback
let newSatellite = `
    case 'satellite':
      return new XYZ({
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        maxZoom: 19,
        attributions: 'Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community'
      });
`;

let oldSatellite = `
    case 'satellite':
      const instanceId = process.env.NEXT_PUBLIC_COPERNICUS_INSTANCE_ID || process.env.VITE_COPERNICUS_INSTANCE_ID;
      if (instanceId && instanceId !== 'your_copernicus_wms_config_id_here') {
        return new TileWMS({
          url: \`https://services.sentinel-hub.com/ogc/wms/\${instanceId}\`,
          params: { 'LAYERS': 'SENTINEL-2-L2A-TRUE-COLOR', 'TILED': true },
          attributions: 'Copernicus Sentinel Data'
        });
      }
      return new TileWMS({
        url: 'https://tiles.maps.eox.at/wms',
        params: { 'LAYERS': 's2cloudless-2020_3857', 'TILED': true },
        attributions: 'Copernicus Sentinel Data, EOX IT Services'
      });
`;

content = content.replace(oldSatellite.trim(), newSatellite.trim());


// Update default style to be brighter and thicker (high contrast)
let newFallbackStyle = `
    // Fallback based on geometry (High Contrast for Engineering)
    if (geomType === 'LineString' || geomType === 'MultiLineString') {
      baseStyle = new Style({ stroke: new Stroke({ color: '#FFD700', width: 4 }) }); // Gold / Yellow
    } else if (geomType === 'Polygon' || geomType === 'MultiPolygon') {
      baseStyle = new Style({ fill: new Fill({ color: 'rgba(0, 255, 255, 0.35)' }), stroke: new Stroke({ color: '#00FFFF', width: 3 }) }); // Cyan
    } else {
      baseStyle = new Style({ image: new CircleStyle({ radius: 8, fill: new Fill({ color: '#FF3366' }), stroke: new Stroke({ color: '#FFF', width: 2 }) }) }); // Pinkish Red
    }
`;

let oldFallbackStyle = `
    // Fallback based on geometry
    if (geomType === 'LineString' || geomType === 'MultiLineString') {
      baseStyle = new Style({ stroke: new Stroke({ color: '#aaaaaa', width: 3 }) });
    } else if (geomType === 'Polygon' || geomType === 'MultiPolygon') {
      baseStyle = new Style({ fill: new Fill({ color: 'rgba(170, 170, 170, 0.25)' }), stroke: new Stroke({ color: '#aaaaaa', width: 2 }) });
    } else {
      baseStyle = new Style({ image: new CircleStyle({ radius: 6, fill: new Fill({ color: '#aaaaaa' }), stroke: new Stroke({ color: '#fff', width: 1 }) }) });
    }
`;

content = content.replace(oldFallbackStyle.trim(), newFallbackStyle.trim());

fs.writeFileSync(file, content);
console.log("Patched MapCanvas.tsx");
