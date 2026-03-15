const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/store/apiService.ts';
let content = fs.readFileSync(file, 'utf8');

content = content.replace(/resolveEvent[\s\S]*?json\(\);\n  \}/, `resolveEvent: async (eventId: string) => {
    const res = await fetch(\`\${API_BASE}/workspace/events/\${eventId}/resolve\`, { method: 'POST' });
    if(!res.ok) throw new Error('Failed to resolve event');
    return res.json();
  },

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
