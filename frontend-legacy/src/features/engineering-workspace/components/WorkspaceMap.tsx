import React, { useEffect, useRef, useState } from 'react';
import Map from 'ol/Map';
import View from 'ol/View';
import TileLayer from 'ol/layer/Tile';
import ImageLayer from 'ol/layer/Image';
import VectorLayer from 'ol/layer/Vector';
import ImageWMS from 'ol/source/ImageWMS';
import XYZ from 'ol/source/XYZ';
import VectorSource from 'ol/source/Vector';
import { Style, Stroke, Circle as CircleStyle, Fill } from 'ol/style';
import { fromLonLat } from 'ol/proj';
import { defaults as defaultControls } from 'ol/control';
import 'ol/ol.css';

import EngineeringToolbar from './EngineeringToolbar';

export default function WorkspaceMap() {
  const mapRef = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<Map | null>(null);
  const [drawSource, setDrawSource] = useState<VectorSource | null>(null);

  // Use the same environmental variable for satellite overlay if needed, default false for canvas
  const copernicusInstanceId = import.meta.env.VITE_COPERNICUS_INSTANCE_ID || 'DEMO_INSTANCE_ID';
  const copernicusWmsUrl = `https://shdata.dataspace.copernicus.eu/ogc/wms/${copernicusInstanceId}`;
  const isSatelliteVisible = false;

  useEffect(() => {
    if (!mapRef.current) return;

    // 1. BASE MAP: CartoDB Dark Matter setup
    const baseLayer = new TileLayer({
      source: new XYZ({
        url: 'https://{a-d}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
        attributions: '&copy; CARTO',
      }),
      zIndex: 0,
    });

    const satelliteLayer = new ImageLayer({
      source: new ImageWMS({
        url: copernicusWmsUrl,
        params: { 'LAYERS': 'TRUE_COLOR' },
        ratio: 1,
        serverType: 'geoserver',
      }),
      visible: isSatelliteVisible,
      zIndex: 1,
    });

    // 2. VECTOR LAYER: GIS Drawing & Editing layer - the actual target
    const editingSource = new VectorSource();
    setDrawSource(editingSource);

    const editableLayer = new VectorLayer({
      source: editingSource,
      style: new Style({
        fill: new Fill({ color: 'rgba(6, 182, 212, 0.2)' }),
        stroke: new Stroke({ color: '#ffcc33', width: 2 }),
        image: new CircleStyle({ radius: 7, fill: new Fill({ color: '#ffcc33' }) }),
      }),
      zIndex: 20,
    });

    // Initialize Map
    const initialMap = new Map({
      target: mapRef.current,
      layers: [baseLayer, satelliteLayer, editableLayer],
      view: new View({
        center: fromLonLat([21.0, 29.0]),
        zoom: 6,
      }),
      controls: defaultControls({ zoom: true, attribution: false }),
    });

    // Dummy click to simulate selection
    initialMap.on('singleclick', (event) => {
      // In a real app we would detect feature and dispatch to PropertiesPanel
      console.log('Clicked coordinates:', event.coordinate);
    });

    setMap(initialMap);

    return () => {
      initialMap.setTarget(undefined);
    };
  }, []); // Re-run if component unmounts

  return (
    <div className="absolute inset-0 bg-[#0a0f1c] z-0">
      <div ref={mapRef} className="w-full h-full" />
      
      {/* Tools for GIS Editing */}
      <EngineeringToolbar map={map} drawSource={drawSource} />

      {/* Crosshair/Center Focus effect */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 pointer-events-none flex items-center justify-center opacity-30 z-[400]">
        <div className="w-16 h-16 border border-cyan-500 rounded-full flex items-center justify-center">
          <div className="w-1 h-1 bg-cyan-500 rounded-full" />
        </div>
      </div>
    </div>
  );
}
