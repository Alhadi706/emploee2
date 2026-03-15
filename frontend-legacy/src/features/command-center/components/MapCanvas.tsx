import React, { useEffect, useRef, useState } from 'react';
import Map from 'ol/Map';
import View from 'ol/View';
import TileLayer from 'ol/layer/Tile';
import ImageLayer from 'ol/layer/Image';
import VectorLayer from 'ol/layer/Vector';
import ImageWMS from 'ol/source/ImageWMS';
import XYZ from 'ol/source/XYZ';
import VectorSource from 'ol/source/Vector';
import GeoJSON from 'ol/format/GeoJSON';
import { Style, Stroke, Circle as CircleStyle, Fill } from 'ol/style';
import { fromLonLat } from 'ol/proj';
import { defaults as defaultControls } from 'ol/control';
import 'ol/ol.css';

// --- MOCK GEOJSON DATA ---
const pipelineGeoJSON = {
  type: 'FeatureCollection',
  features: [
    {
      type: 'Feature',
      properties: { name: 'Sarir-Ajdabiya Pipeline', status: 'active', pressure: 'high' },
      geometry: {
        type: 'LineString',
        coordinates: [
          [22.45, 27.65],
          [21.80, 28.50],
          [21.30, 29.30],
          [20.22, 30.75]
        ]
      }
    }
  ]
};

const pumpStationsGeoJSON = {
  type: 'FeatureCollection',
  features: [
    {
      type: 'Feature',
      properties: { name: 'PS-1 Sarir', type: 'pump', alert: false },
      geometry: { type: 'Point', coordinates: [22.45, 27.65] }
    },
    {
      type: 'Feature',
      properties: { name: 'PS-4 Ajdabiya', type: 'pump', alert: true },
      geometry: { type: 'Point', coordinates: [20.22, 30.75] }
    }
  ]
};

// --- STYLES ---
const pipelineStyle = new Style({
  stroke: new Stroke({
    color: '#06b6d4', // Cyan 500
    width: 4,
  }),
});

const pumpStationStyle = (feature: any) => {
  const isAlert = feature.get('alert');
  return new Style({
    image: new CircleStyle({
      radius: 6,
      fill: new Fill({
        color: isAlert ? '#f97316' : '#3b82f6', // Orange vs Blue
      }),
      stroke: new Stroke({
        color: '#ffffff',
        width: 2,
      }),
    }),
  });
};

export default function MapCanvas() {
  const mapRef = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<Map | null>(null);

  // Environmental variable for Copernicus WMS
  const copernicusInstanceId = import.meta.env.VITE_COPERNICUS_INSTANCE_ID || 'DEMO_INSTANCE_ID';
  const copernicusWmsUrl = `https://shdata.dataspace.copernicus.eu/ogc/wms/${copernicusInstanceId}`;

  // This would ideally come from a global store (e.g., Zustand or Redux)
  const isSatelliteVisible = false;

  useEffect(() => {
    if (!mapRef.current) return;

    // 1. BASE MAP: CartoDB Dark Matter setup
    const baseLayer = new TileLayer({
      source: new XYZ({
        url: 'https://{a-d}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
        attributions: '&copy; OpenStreetMap contributors &copy; CARTO',
      }),
      zIndex: 0,
    });

    // 2. SATELLITE LAYER: Copernicus Sentinel-2 True Color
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

    // 3. VECTOR LAYER: Infrastructure Pipelines
    const pipelineLayer = new VectorLayer({
      source: new VectorSource({
        features: new GeoJSON().readFeatures(pipelineGeoJSON, {
          featureProjection: 'EPSG:3857',
        }),
      }),
      style: pipelineStyle,
      zIndex: 10,
    });

    // 4. VECTOR LAYER: Infrastructure Pump Stations
    const pumpStationsLayer = new VectorLayer({
      source: new VectorSource({
        features: new GeoJSON().readFeatures(pumpStationsGeoJSON, {
          featureProjection: 'EPSG:3857',
        }),
      }),
      style: pumpStationStyle,
      zIndex: 11,
    });

    // Initialize Map
    const initialMap = new Map({
      target: mapRef.current,
      layers: [baseLayer, satelliteLayer, pipelineLayer, pumpStationsLayer],
      view: new View({
        center: fromLonLat([21.0, 29.0]), // Longitude, Latitude focus on Libya
        zoom: 6,
      }),
      controls: defaultControls({ zoom: true, attribution: false }),
    });

    setMap(initialMap);

    return () => {
      initialMap.setTarget(undefined);
    };
  }, []); // Re-run if component unmounts

  return (
    <div className="absolute inset-0 bg-[#0a0f1c] z-0">
      <div ref={mapRef} className="w-full h-full" />

      {/* Crosshair/Center Focus effect (Sovereign styling) */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 pointer-events-none flex items-center justify-center opacity-30 z-[400]">
        <div className="w-16 h-16 border border-cyan-500 rounded-full flex items-center justify-center">
          <div className="w-1 h-1 bg-cyan-500 rounded-full" />
        </div>
      </div>
    </div>
  );
}
