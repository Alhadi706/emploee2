const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/store/apiService.ts';
let content = fs.readFileSync(file, 'utf8');

if (!content.includes('getTemporalPatterns:')) {
    content = content.replace(/resolveEvent: async \(eventId: string\) => \{([^}]+)\}/, `resolveEvent: async (eventId: string) => {$1},

  getTemporalPatterns: async () => {
    const res = await fetch(\`\${API_BASE}/workspace/temporal-analysis/patterns\`);
    if (!res.ok) throw new Error('Failed to fetch patterns');
    return res.json();
  },

  getTemporalAssets: async () => {
    const res = await fetch(\`\${API_BASE}/workspace/temporal-analysis/assets\`);
    if (!res.ok) throw new Error('Failed to fetch temporal assets');
    return res.json();
  }`);
    fs.writeFileSync(file, content);
    console.log("Patched apiService.ts with temporal endpoints");
} else {
    console.log("apiService.ts already patched.");
}
