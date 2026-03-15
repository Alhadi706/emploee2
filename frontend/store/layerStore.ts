import { create } from 'zustand';
import { workspaceApi } from './apiService';

export interface BaseLayer {
  id: string;
  projectId: string;
  name: string;
  layer_type?: string;
  description: string;
  owner_name: string;
  owner_email: string;
  owner_phone: string;
  department: string;
  group: string;
  visible: boolean;
  color: string;
  featureCount: number;
}

interface LayerState {
  layers: BaseLayer[];
  activeLayerId: string | null;
  addLayer: (layer: Omit<BaseLayer, 'id' | 'featureCount' | 'visible' | 'color' | 'group'>) => void;
  removeLayer: (id: string) => void;
  renameLayer: (id: string, newName: string) => void;
  toggleLayerVisibility: (id: string) => void;
  setActiveLayer: (id: string) => void;
  updateFeatureCount: (id: string, count: number) => void;
  reorderLayer: (id: string, direction: 'up' | 'down') => void;
  loadLayers: (projectId: string) => Promise<void>;
}

const getNextColor = () => {
  const colors = ['bg-blue-500', 'bg-cyan-500', 'bg-sky-500', 'bg-emerald-500', 'bg-yellow-500', 'bg-purple-500', 'bg-pink-500'];
  return colors[Math.floor(Math.random() * colors.length)];
};

export const useLayerStore = create<LayerState>((set) => ({
  layers: [
    { 
      id: 'layer-1', 
      projectId: 'proj-1', 
      name: 'طبقة البنية التحتية الافتراضية', 
      description: 'الوصف الافتراضي',
      owner_name: 'مدير النظام',
      owner_email: 'admin@d-me.ly',
      owner_phone: '218910000000',
      department: 'الهندسة',
      group: 'المشروع', 
      visible: true, 
      color: 'bg-indigo-500', 
      featureCount: 0 
    }
  ],
  activeLayerId: 'layer-1',
  loadLayers: async (projectId) => {
    try {
      const layers = await workspaceApi.getLayers(projectId);
      if(layers.length) set({ layers, activeLayerId: layers[0].id });
    } catch (e) { console.error(e) }
  },
  
  addLayer: (layerData) => {
    let id = `layer-${Date.now()}`;
    workspaceApi.createLayer({project_id: layerData.projectId, name: layerData.name, description: layerData.description, department: layerData.department, owner_name: layerData.owner_name, layer_type: layerData.layer_type, owner_email: layerData.owner_email, owner_phone: layerData.owner_phone, color: '#3b82f6', visible: true}).then(r => id = r.id).catch(console.error);
    set((state) => {
    const newLayer: BaseLayer = {
      ...layerData,
      id: `layer-${Date.now()}`,
      group: 'المشروع',
      visible: true,
      color: getNextColor(),
      featureCount: 0
    };
    return {
      layers: [newLayer, ...state.layers],
      activeLayerId: newLayer.id
    };
  });
  },

  removeLayer: (id) => set((state) => {
    const remaining = state.layers.filter(l => l.id !== id);
    return {
      layers: remaining,
      activeLayerId: state.activeLayerId === id ? (remaining.length > 0 ? remaining[0].id : null) : state.activeLayerId
    };
  }),

  renameLayer: (id, newName) => set((state) => ({
    layers: state.layers.map(l => l.id === id ? { ...l, name: newName } : l)
  })),

  toggleLayerVisibility: (id) => set((state) => ({
    layers: state.layers.map(layer => layer.id === id ? { ...layer, visible: !layer.visible } : layer)
  })),

  setActiveLayer: (id) => set({ activeLayerId: id }),

  updateFeatureCount: (id, count) => set((state) => ({
    layers: state.layers.map(layer => layer.id === id ? { ...layer, featureCount: count } : layer)
  })),

  reorderLayer: (id, direction) => set((state) => {
    const index = state.layers.findIndex(l => l.id === id);
    if (index < 0) return state;
    if (direction === 'up' && index > 0) {
      const newLayers = [...state.layers];
      [newLayers[index - 1], newLayers[index]] = [newLayers[index], newLayers[index - 1]];
      return { layers: newLayers };
    }
    if (direction === 'down' && index < state.layers.length - 1) {
      const newLayers = [...state.layers];
      [newLayers[index + 1], newLayers[index]] = [newLayers[index], newLayers[index + 1]];
      return { layers: newLayers };
    }
    return state;
  })
}));
