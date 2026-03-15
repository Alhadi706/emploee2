const fs = require('fs');
const p = './app/dashboard/gis-sovereignty/engineering-workspace/components/MapCanvas.tsx';
let d = fs.readFileSync(p, 'utf8');

d = d.replace(/type: 'Feature',\n\s*asset_id: id,/g, "type: 'Feature',\n          id: id,");

fs.writeFileSync(p, d);
