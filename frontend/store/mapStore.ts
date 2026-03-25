import { create } from 'zustand';

export type BaseMapType = 'osm' | 'dark' | 'light' | 'terrain' | 'satellite';

interface MapState {
  zoom: number;
  center: [number, number];
  projection: string;
  baseMap: BaseMapType;
  setZoom: (zoom: number) => void;
  setCenter: (center: [number, number]) => void;
  setBaseMap: (baseMap: BaseMapType) => void;
}

export const useMapStore = create<MapState>((set) => ({
  zoom: 5,
  center: [17, 27],
  projection: 'EPSG:3857',
  baseMap: 'satellite',
  setZoom: (zoom) => set({ zoom }),
  setCenter: (center) => set({ center }),
  setBaseMap: (baseMap) => set({ baseMap })
}));
