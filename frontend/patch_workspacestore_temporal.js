const fs = require('fs');
let file = '/home/alhadi/digital-dashboard/store/workspaceStore.ts';
let content = fs.readFileSync(file, 'utf8');

if (!content.includes('TemporalPattern')) {
    let interfaceMatch = 'export interface AssetEvent {';
    let newInterfaces = `export interface TemporalPattern {
  analysis_id: string;
  asset_id: string;
  analysis_type: string;
  confidence_score: number;
  detected_pattern: string;
  first_detected: string;
  last_updated: string;
}

export interface AssetEvent {`;

    content = content.replace(interfaceMatch, newInterfaces);

    let stateInterfaceMatch = 'interface WorkspaceState {';
    let newStateInterface = `interface WorkspaceState {
  temporalPatterns: TemporalPattern[];
  loadTemporalPatterns: () => Promise<void>;`;

    content = content.replace(stateInterfaceMatch, newStateInterface);

    let initialStateMatch = 'events: [],\n  loadEvents: async () => {';
    let newInitialState = `events: [],
  temporalPatterns: [],
  loadTemporalPatterns: async () => {
    try {
      const patterns = await workspaceApi.getTemporalPatterns();
      set({ temporalPatterns: patterns });
    } catch(e) { console.error(e); }
  },
  loadEvents: async () => {`;

    content = content.replace(initialStateMatch, newInitialState);
    fs.writeFileSync(file, content);
    console.log("Patched workspaceStore.ts for temporal analysis");
} else {
    console.log("workspaceStore.ts already patched.");
}
