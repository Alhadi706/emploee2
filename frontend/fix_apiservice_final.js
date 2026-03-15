const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/store/apiService.ts';
let content = fs.readFileSync(file, 'utf8');

// The problematic part starts from "resolveEvent: async (eventId: string)" down to the end of the file.
// Let's truncate and append properly

content = content.replace(/resolveEvent: async \(eventId: string\)[\s\S]*?json\(\);\n  \}/, `resolveEvent: async (eventId: string) => {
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

content = content.replace(/}\/workspace\/events\/\${eventId}\/resolve`[\s\S]*$/, ""); // Clean up any garbage left behind
if(!content.trim().endsWith("};")) {
    content += "\n};";
}

fs.writeFileSync(file, content);
