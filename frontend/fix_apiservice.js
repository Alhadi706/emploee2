const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/store/apiService.ts';
let content = fs.readFileSync(file, 'utf8');

// I'll just rewrite the end of the file.
let lastCommaSearch = '}).then(r => r.json()),';
if (!content.includes('}).then(r => r.json()),\n\n  async getEvents')) {
    content = content.replace(/}\)\.then\(r => r\.json\(\)\),\n\n  async getEvents\(\) \{/, '}).then(r => r.json()),\n  getEvents: async () => {');
}

// Just match the whole getEvents method and replace with arrow fns.
content = content.replace(/async getEvents\(\) \{/g, 'getEvents: async () => {');
content = content.replace(/async resolveEvent\(eventId: string\) \{/g, 'resolveEvent: async (eventId: string) => {');

// ensure comma is between getEvents and resolveEvent
content = content.replace(/return res\.json\(\);\n  \}\n\n  resolveEvent/g, 'return res.json();\n  },\n\n  resolveEvent');

fs.writeFileSync(file, content);
