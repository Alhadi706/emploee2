const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/store/apiService.ts';
let content = fs.readFileSync(file, 'utf8');

if (!content.includes('getEvents')) {
    let oldClassEnd = '};';
    let newClassMethods = `
  async getEvents() {
    const res = await fetch(\`\${API_BASE}/workspace/events\`);
    if(!res.ok) throw new Error('Failed to fetch events');
    return res.json();
  }

  async resolveEvent(eventId: string) {
    const res = await fetch(\`\${API_BASE}/workspace/events/\${eventId}/resolve\`, { method: 'POST' });
    if(!res.ok) throw new Error('Failed to resolve event');
    return res.json();
  }
};`;

    content = content.replace(/};\s*$/, newClassMethods);
    fs.writeFileSync(file, content);
    console.log("Patched apiService.ts");
} else {
    console.log("apiService.ts already patched.");
}
