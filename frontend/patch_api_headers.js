const fs = require('fs');
let content = fs.readFileSync('store/apiService.ts', 'utf8');

content = content.replace(
    /headers: \{ 'Content-Type': 'application\/json' \}/g,
    "headers: { 'Content-Type': 'application/json', 'X-Tenant-ID': 'default', 'X-Tenant-Code': 'default' }"
);

content = content.replace(
    /fetch\(`\$\{API_BASE\}\/api\/v1\/workspace\/projects`\)/g,
    "fetch(`${API_BASE}/api/v1/workspace/projects`, { headers: { 'X-Tenant-ID': 'default', 'X-Tenant-Code': 'default' } })"
);

content = content.replace(
    /fetch\(`\$\{API_BASE\}\/api\/v1\/workspace\/layers\?projectId=\$\{projectId\}`\)/g,
    "fetch(`${API_BASE}/api/v1/workspace/layers?projectId=${projectId}`, { headers: { 'X-Tenant-ID': 'default', 'X-Tenant-Code': 'default' } })"
);

content = content.replace(
    /fetch\(`\$\{API_BASE\}\/api\/v1\/workspace\/assets\?projectId=\$\{projectId\}`\)/g,
    "fetch(`${API_BASE}/api/v1/workspace/assets?projectId=${projectId}`, { headers: { 'X-Tenant-ID': 'default', 'X-Tenant-Code': 'default' } })"
);

content = content.replace(
    /method: 'DELETE'/g,
    "method: 'DELETE', headers: { 'X-Tenant-ID': 'default', 'X-Tenant-Code': 'default' }"
);

fs.writeFileSync('store/apiService.ts', content);
