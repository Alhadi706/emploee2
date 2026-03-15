const fs = require('fs');
let content = fs.readFileSync('store/apiService.ts', 'utf8');

if (!content.includes('X-Tenant-ID')) {
    content = content.replace(
        "headers: { 'Content-Type': 'application/json' },",
        "headers: { 'Content-Type': 'application/json', 'X-Tenant-ID': 'default', 'X-Tenant-Code': 'default' },"
    );
    content = content.replace(
        "const response = await fetch(endpoint);",
        "const response = await fetch(endpoint, { headers: { 'X-Tenant-ID': 'default', 'X-Tenant-Code': 'default' } });"
    );
    content = content.replace(
        "const response = await fetch(endpoint, {",
        "const response = await fetch(endpoint, {"
    );
    fs.writeFileSync('store/apiService.ts', content);
    console.log("Patched apiService.ts to include tenant headers");
} else {
    console.log("Already patched");
}
