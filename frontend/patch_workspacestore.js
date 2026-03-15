const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/store/workspaceStore.ts';
let content = fs.readFileSync(file, 'utf8');

if (!content.includes('events: any[]')) {
    let interfaceMatch = 'interface WorkspaceState {';
    let newInterface = `export interface AssetEvent {
  event_id: string;
  asset_id: string;
  event_type: string;
  severity: string;
  timestamp: string;
  description: string;
  resolved: boolean;
}

interface WorkspaceState {
  events: AssetEvent[];
  loadEvents: () => Promise<void>;
  resolveEvent: (id: string) => Promise<void>;`;

    content = content.replace(interfaceMatch, newInterface);
    
    let initialStateMatch = 'export const useWorkspaceStore = create<WorkspaceState>((set) => ({';
    let newInitialState = `export const useWorkspaceStore = create<WorkspaceState>((set) => ({
  events: [],
  loadEvents: async () => {
    try {
      const evs = await workspaceApi.getEvents();
      set({ events: evs });
    } catch(e) { console.error(e) }
  },
  resolveEvent: async (id) => {
    try {
      await workspaceApi.resolveEvent(id);
      set(state => ({ events: state.events.filter(e => e.event_id !== id) }));
    } catch(e) { console.error(e) }
  },`;
    content = content.replace(initialStateMatch, newInitialState);
    
    fs.writeFileSync(file, content);
    console.log("Patched workspaceStore.ts");
} else {
    console.log("workspaceStore.ts already patched.");
}
