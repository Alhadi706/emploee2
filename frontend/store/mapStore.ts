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
  zoom: 13,
  center: [13.1913, 32.8872],
  projection: 'EPSG:3857',
  baseMap: 'dark',
  setZoom: (zoom) => set({ zoom }),
  setCenter: (center) => set({ center }),
  setBaseMap: (baseMap) => set({ baseMap })
}));
