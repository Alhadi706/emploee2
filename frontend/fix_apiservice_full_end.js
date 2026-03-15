const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/store/apiService.ts';
let content = fs.readFileSync(file, 'utf8');

// Strip everything after deleteAsset
let cleanPrefix = content.split("deleteAsset:")[0];

let properEnd = `deleteAsset: async (id: string) => await fetch(\`\${API_BASE}/api/v1/workspace/assets/\${id}\`, {
      method: 'DELETE', headers: { 'X-Tenant-ID': 'demo_tenant', 'X-Tenant-Code': 'demo_tenant' }
    }).then(r => r.json()),

  getEvents: async () => {
    const res = await fetch(\`\${API_BASE}/api/v1/workspace/events\`);
    if(!res.ok) throw new Error('Failed to fetch events');
    return res.json();
  },

  resolveEvent: async (eventId: string) => {
    const res = await fetch(\`\${API_BASE}/api/v1/workspace/events/\${eventId}/resolve\`, { method: 'POST' });
    if(!res.ok) throw new Error('Failed to resolve event');
    return res.json();
  },

  getTemporalPatterns: async () => {
    const res = await fetch(\`\${API_BASE}/api/v1/workspace/temporal-analysis/patterns\`);
    if (!res.ok) throw new Error('Failed to fetch patterns');
    return res.json();
  },

  getTemporalAssets: async () => {
    const res = await fetch(\`\${API_BASE}/api/v1/workspace/temporal-analysis/assets\`);
    if (!res.ok) throw new Error('Failed to fetch temporal assets');
    return res.json();
  }
};`;

fs.writeFileSync(file, cleanPrefix + properEnd);
console.log("Rewrote tail of apiService.ts");
