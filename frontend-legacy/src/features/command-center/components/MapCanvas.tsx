import React, { useEffect, useRef, useImperativeHandle, forwardRef } from 'react';
import Map from 'ol/Map';
import View from 'ol/View';
import TileLayer from 'ol/layer/Tile';
import ImageLayer from 'ol/layer/Image';
import VectorLayer from 'ol/layer/Vector';
import ImageWMS from 'ol/source/ImageWMS';
import XYZ from 'ol/source/XYZ';
import VectorSource from 'ol/source/Vector';
import GeoJSON from 'ol/format/GeoJSON';
import Feature from 'ol/Feature';
import Point from 'ol/geom/Point';
import Polygon from 'ol/geom/Polygon';
import { Style, Stroke, Circle as CircleStyle, Fill, Text as OLText } from 'ol/style';
import { fromLonLat } from 'ol/proj';
import { defaults as defaultControls } from 'ol/control';
import 'ol/ol.css';
import type { LeakCandidate, EmissionPoint } from '../../../lib/api';

// ─────────────────────────────────────────────────────────────
// Static mock data
// ─────────────────────────────────────────────────────────────
const pipelineGeoJSON = {
  type: 'FeatureCollection',
  features: [
    {
      type: 'Feature',
      properties: { name: 'Sarir-Ajdabiya Pipeline', status: 'active' },
      geometry: {
        type: 'LineString',
        coordinates: [[22.45, 27.65], [21.80, 28.50], [21.30, 29.30], [20.22, 30.75]],
      },
    },
  ],
};

const pumpStationsGeoJSON = {
  type: 'FeatureCollection',
  features: [
    { type: 'Feature', properties: { name: 'PS-1 Sarir', alert: false }, geometry: { type: 'Point', coordinates: [22.45, 27.65] } },
    { type: 'Feature', properties: { name: 'PS-4 Ajdabiya', alert: true }, geometry: { type: 'Point', coordinates: [20.22, 30.75] } },
  ],
};

// ─────────────────────────────────────────────────────────────
// Colour helpers (MNT-S13.8)
// ─────────────────────────────────────────────────────────────
const EMISSION_COLORS: Record<string, { fill: string; radius: number }> = {
  'critical-red':   { fill: 'rgba(220, 38, 38, 0.90)', radius: 11 },
  'high-orange':    { fill: 'rgba(234, 88, 12, 0.85)', radius: 9 },
  'medium-yellow':  { fill: 'rgba(234, 179, 8, 0.80)', radius: 7 },
  'flow-blue':      { fill: 'rgba(14, 165, 233, 0.75)', radius: 6 },
};

const CANDIDATE_CONFIDENCE_STROKE: Record<string, string> = {
  high:     'rgba(220, 38, 38, 0.85)',
  moderate: 'rgba(234, 88, 12, 0.70)',
  weak:     'rgba(100, 116, 139, 0.50)',
};

const SUBTYPE_ICON_COLOR: Record<string, string> = {
  valve_chamber_leak: 'rgba(251, 191, 36, 0.95)',
  pipe_body_leak:     'rgba(239, 68, 68, 0.90)',
  unknown:            'rgba(148, 163, 184, 0.70)',
};

// ─────────────────────────────────────────────────────────────
// Style factories
// ─────────────────────────────────────────────────────────────
const pipelineStyle = new Style({
  stroke: new Stroke({ color: '#06b6d4', width: 3 }),
});

const pumpStationStyle = (feature: any) => new Style({
  image: new CircleStyle({
    radius: 6,
    fill: new Fill({ color: feature.get('alert') ? '#f97316' : '#3b82f6' }),
    stroke: new Stroke({ color: '#ffffff', width: 2 }),
  }),
});

function emissionPointStyle(ep: EmissionPoint): Style {
  const cfg = EMISSION_COLORS[ep.color_code] ?? EMISSION_COLORS['flow-blue'];
  return new Style({
    image: new CircleStyle({
      radius: cfg.radius,
      fill: new Fill({ color: cfg.fill }),
      stroke: new Stroke({
        color: ep.is_longitudinal ? '#67e8f9' : '#ffffff',
        width: ep.is_longitudinal ? 2.5 : 1.5,
      }),
    }),
    text: cfg.radius >= 9
      ? new OLText({
          text: `${(ep.anomaly_score * 100).toFixed(0)}%`,
          font: 'bold 9px sans-serif',
          fill: new Fill({ color: '#fff' }),
          offsetY: -16,
        })
      : undefined,
  });
}

function candidatePolygonStyle(cand: LeakCandidate): Style {
  const stroke = CANDIDATE_CONFIDENCE_STROKE[cand.confidence] ?? CANDIDATE_CONFIDENCE_STROKE.weak;
  return new Style({
    stroke: new Stroke({ color: stroke, width: cand.confidence === 'high' ? 2.5 : 1.5, lineDash: [6, 3] }),
    fill:   new Fill({ color: stroke.replace('0.85', '0.08').replace('0.70', '0.06').replace('0.50', '0.04') }),
  });
}

function subtypeMarkerStyle(cand: LeakCandidate): Style {
  const color = SUBTYPE_ICON_COLOR[cand.leak_subtype] ?? SUBTYPE_ICON_COLOR.unknown;
  const isValve = cand.leak_subtype === 'valve_chamber_leak';
  return new Style({
    image: new CircleStyle({
      radius: isValve ? 9 : 7,
      fill:   new Fill({ color }),
      stroke: new Stroke({ color: '#0f172a', width: 2 }),
    }),
    text: new OLText({
      text: isValve ? '⚡' : '●',
      font: `bold ${isValve ? 11 : 9}px sans-serif`,
      fill: new Fill({ color: '#0f172a' }),
    }),
  });
}

// ─────────────────────────────────────────────────────────────
// Public API exposed via ref
// ─────────────────────────────────────────────────────────────
export interface MapCanvasHandle {
  loadCandidates: (candidates: LeakCandidate[]) => void
  clearCandidates: () => void
  panToCandidate: (candidate: LeakCandidate) => void
  setHeatmapVisible: (v: boolean) => void
}

// ─────────────────────────────────────────────────────────────
// MapCanvas component
// ─────────────────────────────────────────────────────────────
interface Props {
  showHeatmap?: boolean
}

const MapCanvas = forwardRef<MapCanvasHandle, Props>(function MapCanvas({ showHeatmap = false }, ref) {
  const mapRef     = useRef<HTMLDivElement>(null);
  const mapObjRef  = useRef<Map | null>(null);

  // OL vector sources for dynamic data (MNT-S13.8)
  const heatmapSrcRef   = useRef(new VectorSource());   // emission points
  const polygonSrcRef   = useRef(new VectorSource());   // candidate polygons
  const markerSrcRef    = useRef(new VectorSource());   // center markers (subtype icon)

  const copernicusWmsUrl = `https://shdata.dataspace.copernicus.eu/ogc/wms/${
    import.meta.env.VITE_COPERNICUS_INSTANCE_ID || 'DEMO_INSTANCE_ID'
  }`;

  useEffect(() => {
    if (!mapRef.current) return;

    const baseLayer = new TileLayer({
      source: new XYZ({
        url: 'https://{a-d}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
        attributions: '&copy; OpenStreetMap contributors &copy; CARTO',
      }),
      zIndex: 0,
    });

    const satelliteLayer = new ImageLayer({
      source: new ImageWMS({
        url: copernicusWmsUrl,
        params: { LAYERS: 'TRUE_COLOR' },
        ratio: 1,
        serverType: 'geoserver',
      }),
      visible: false,
      zIndex: 1,
    });

    const pipelineLayer = new VectorLayer({
      source: new VectorSource({
        features: new GeoJSON().readFeatures(pipelineGeoJSON, { featureProjection: 'EPSG:3857' }),
      }),
      style: pipelineStyle,
      zIndex: 10,
    });

    const pumpLayer = new VectorLayer({
      source: new VectorSource({
        features: new GeoJSON().readFeatures(pumpStationsGeoJSON, { featureProjection: 'EPSG:3857' }),
      }),
      style: pumpStationStyle,
      zIndex: 11,
    });

    // MNT-S13.8: Candidate polygon layer (dashed, confidence-coloured)
    const polygonLayer = new VectorLayer({
      source: polygonSrcRef.current,
      zIndex: 20,
    });

    // MNT-S13.8: Emission heatmap layer (coloured circles per emission point)
    const heatmapLayer = new VectorLayer({
      source: heatmapSrcRef.current,
      visible: showHeatmap,
      zIndex: 25,
      properties: { id: 'heatmap' },
    });

    // MNT-S13.8: Subtype marker layer (valve ⚡ vs pipe ● per candidate center)
    const markerLayer = new VectorLayer({
      source: markerSrcRef.current,
      zIndex: 30,
    });

    const map = new Map({
      target: mapRef.current,
      layers: [baseLayer, satelliteLayer, pipelineLayer, pumpLayer, polygonLayer, heatmapLayer, markerLayer],
      view: new View({
        center: fromLonLat([21.0, 29.0]),
        zoom: 6,
      }),
      controls: defaultControls({ zoom: true, attribution: false }),
    });

    mapObjRef.current = map;
    return () => { map.setTarget(undefined); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Toggle heatmap visibility when prop changes
  useEffect(() => {
    if (!mapObjRef.current) return;
    mapObjRef.current.getLayers().forEach((lyr: any) => {
      if (lyr.get?.('id') === 'heatmap') lyr.setVisible(showHeatmap);
    });
  }, [showHeatmap]);

  // ─── Expose imperative API ─────────────────────────────────
  useImperativeHandle(ref, () => ({
    loadCandidates(candidates: LeakCandidate[]) {
      heatmapSrcRef.current.clear();
      polygonSrcRef.current.clear();
      markerSrcRef.current.clear();

      candidates.forEach(cand => {
        // 1. Candidate polygon
        if (cand.geometry_polygon?.length >= 3) {
          const coords = cand.geometry_polygon.map(([lon, lat]) => fromLonLat([lon, lat]));
          const poly = new Feature({ geometry: new Polygon([coords]), candidateId: cand.candidate_id });
          poly.setStyle(candidatePolygonStyle(cand));
          polygonSrcRef.current.addFeature(poly);
        }

        // 2. Center subtype marker
        const centerFeat = new Feature({
          geometry: new Point(fromLonLat([cand.center_lon, cand.center_lat])),
          candidateId: cand.candidate_id,
          subtype: cand.leak_subtype,
          labelAr: cand.label_ar,
        });
        centerFeat.setStyle(subtypeMarkerStyle(cand));
        markerSrcRef.current.addFeature(centerFeat);

        // 3. Emission points heatmap
        (cand.emission_points ?? []).forEach(ep => {
          const feat = new Feature({
            geometry: new Point(fromLonLat([ep.lon, ep.lat])),
            emissionId: ep.point_id,
            colorCode: ep.color_code,
            descriptionAr: ep.description_ar,
          });
          feat.setStyle(emissionPointStyle(ep));
          heatmapSrcRef.current.addFeature(feat);
        });
      });
    },

    clearCandidates() {
      heatmapSrcRef.current.clear();
      polygonSrcRef.current.clear();
      markerSrcRef.current.clear();
    },

    panToCandidate(cand: LeakCandidate) {
      mapObjRef.current?.getView().animate({
        center: fromLonLat([cand.center_lon, cand.center_lat]),
        zoom: 14,
        duration: 800,
      });
    },

    setHeatmapVisible(v: boolean) {
      mapObjRef.current?.getLayers().forEach((lyr: any) => {
        if (lyr.get?.('id') === 'heatmap') lyr.setVisible(v);
      });
    },
  }), []);

  return (
    <div className="absolute inset-0 bg-[#0a0f1c] z-0">
      <div ref={mapRef} className="w-full h-full" />
      {/* Sovereign crosshair */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 pointer-events-none flex items-center justify-center opacity-20 z-[400]">
        <div className="w-16 h-16 border border-cyan-500 rounded-full flex items-center justify-center">
          <div className="w-1 h-1 bg-cyan-500 rounded-full" />
        </div>
      </div>
    </div>
  );
});

export default MapCanvas;
