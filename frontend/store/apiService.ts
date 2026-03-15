export const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const workspaceApi = {
    getProjects: async () => await fetch(`${API_BASE}/api/v1/workspace/projects`, { headers: { 'X-Tenant-ID': 'demo_tenant', 'X-Tenant-Code': 'demo_tenant' } }).then(r => r.json()),
    createProject: async (data: any) => await fetch(`${API_BASE}/api/v1/workspace/projects`, {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Tenant-ID': 'demo_tenant', 'X-Tenant-Code': 'demo_tenant' }, body: JSON.stringify(data)
    }).then(r => r.json()),
    
    getLayers: async (projectId: string) => await fetch(`${API_BASE}/api/v1/workspace/layers?projectId=${projectId}`, { headers: { 'X-Tenant-ID': 'demo_tenant', 'X-Tenant-Code': 'demo_tenant' } }).then(r => r.json()),
    createLayer: async (data: any) => await fetch(`${API_BASE}/api/v1/workspace/layers`, {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Tenant-ID': 'demo_tenant', 'X-Tenant-Code': 'demo_tenant' }, body: JSON.stringify(data)
    }).then(r => r.json()),
    
    getAssets: async (projectId: string) => await fetch(`${API_BASE}/api/v1/workspace/assets?projectId=${projectId}`, { headers: { 'X-Tenant-ID': 'demo_tenant', 'X-Tenant-Code': 'demo_tenant' } }).then(r => r.json()),
    createAsset: async (data: any) => await fetch(`${API_BASE}/api/v1/workspace/assets`, {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Tenant-ID': 'demo_tenant', 'X-Tenant-Code': 'demo_tenant' }, body: JSON.stringify(data)
    }).then(r => r.json()),
    updateAsset: async (id: string, data: any) => await fetch(`${API_BASE}/api/v1/workspace/assets/${id}`, {
        method: 'PUT', headers: { 'Content-Type': 'application/json', 'X-Tenant-ID': 'demo_tenant', 'X-Tenant-Code': 'demo_tenant' }, body: JSON.stringify(data)
    }).then(r => r.json()),
    deleteAsset: async (id: string) => await fetch(`${API_BASE}/api/v1/workspace/assets/${id}`, {
      method: 'DELETE', headers: { 'X-Tenant-ID': 'demo_tenant', 'X-Tenant-Code': 'demo_tenant' }
    }).then(r => r.json()),

  getEvents: async () => {
    const res = await fetch(`${API_BASE}/api/v1/workspace/events`);
    if(!res.ok) throw new Error('Failed to fetch events');
    return res.json();
  },

  resolveEvent: async (eventId: string) => {
    const res = await fetch(`${API_BASE}/api/v1/workspace/events/${eventId}/resolve`, { method: 'POST' });
    if(!res.ok) throw new Error('Failed to resolve event');
    return res.json();
  },

  getTemporalPatterns: async () => {
    const res = await fetch(`${API_BASE}/api/v1/workspace/temporal-analysis/patterns`);
    if (!res.ok) throw new Error('Failed to fetch patterns');
    return res.json();
  },

  getTemporalAssets: async () => {
    const res = await fetch(`${API_BASE}/api/v1/workspace/temporal-analysis/assets`);
    if (!res.ok) throw new Error('Failed to fetch temporal assets');
    return res.json();
  }
};
