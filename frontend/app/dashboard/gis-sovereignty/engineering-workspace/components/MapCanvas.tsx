'use client';

import React, { useEffect, useRef } from 'react';
import 'ol/ol.css';
import Map from 'ol/Map';
import View from 'ol/View';
import TileLayer from 'ol/layer/Tile';
import OSM from 'ol/source/OSM';
import XYZ from 'ol/source/XYZ';
import TileWMS from 'ol/source/TileWMS';
import { fromLonLat, toLonLat } from 'ol/proj';
import VectorLayer from 'ol/layer/Vector';
import VectorSource from 'ol/source/Vector';
import { Draw, Modify, Select, Snap } from 'ol/interaction';
import { Style, Fill, Stroke, Circle as CircleStyle } from 'ol/style';
import GeoJSON from 'ol/format/GeoJSON';
import Overlay from 'ol/Overlay';
import { getArea, getLength } from 'ol/sphere';
import { LineString, Polygon } from 'ol/geom';
import { useMapStore, BaseMapType } from '@/store/mapStore';
import { useLayerStore } from '@/store/layerStore';
import { useWorkspaceStore } from '@/store/workspaceStore';

const getBaseMapSource = (type: BaseMapType) => {
  switch (type) {
    case 'satellite':
      return new XYZ({
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        maxZoom: 19,
        attributions: 'Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community'
      });
    case 'terrain':
      return new XYZ({ url: 'https://tile.opentopomap.org/{z}/{x}/{y}.png', maxZoom: 17, attributions: 'OpenTopoMap' });
    case 'dark':
      return new XYZ({ url: 'https://basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png', attributions: 'CartoDB' });
    case 'light':
      return new XYZ({ url: 'https://basemaps.cartocdn.com/light_all/{z}/{x}/{y}.png', attributions: 'CartoDB' });
    case 'osm':
    default:
      return new OSM();
  }
};

const formatLength = (line: LineString) => {
  const length = getLength(line);
  return length > 100 ? (length / 1000).toFixed(2) + ' km' : Math.round(length) + ' m';
};

const formatArea = (polygon: Polygon) => {
  const area = getArea(polygon);
  return area > 10000 ? (area / 1000000).toFixed(2) + ' km²' : Math.round(area) + ' m²';
};

const defaultFeatureStyle = (feature: any) => {
  const geomType = feature.getGeometry().getType();
  const props = feature.get('properties');
  const assetType = props?.asset_type;
  const isLowHealth = props?.health_score < 40; // Example threshold
  
  let baseStyle: Style | Style[];

  if (assetType === 'Pipeline') {
    baseStyle = [
      new Style({ stroke: new Stroke({ color: 'rgba(57, 255, 20, 0.4)', width: 8 }) }), // Neon Green Glow
      new Style({ stroke: new Stroke({ color: '#39ff14', width: 3 }) }) // Main line
    ];
  } else if (assetType === 'Pump Station') {
    baseStyle = new Style({
      image: new CircleStyle({
        radius: 8,
        fill: new Fill({ color: '#007FFF' }), // Azure Blue
        stroke: new Stroke({ color: '#fff', width: 2 })
      })
    });
  } else if (assetType === 'Valve' || assetType === 'Sensor') {
    baseStyle = new Style({
      image: new CircleStyle({
        radius: 6,
        fill: new Fill({ color: assetType === 'Valve' ? '#FF8C00' : '#800080' }), // Orange vs Purple
        stroke: new Stroke({ color: '#fff', width: 2 })
      })
    });
  } else if (assetType === 'Reservoir') {
    baseStyle = new Style({
      fill: new Fill({ color: 'rgba(0, 255, 255, 0.4)' }), // Cyan Fill
      stroke: new Stroke({ color: '#00ffff', width: 2 })
    });
  } else {
    // Fallback based on geometry (High Contrast for Engineering)
    if (geomType === 'LineString' || geomType === 'MultiLineString') {
      baseStyle = new Style({ stroke: new Stroke({ color: '#FFD700', width: 4 }) }); // Gold / Yellow
    } else if (geomType === 'Polygon' || geomType === 'MultiPolygon') {
      baseStyle = new Style({ fill: new Fill({ color: 'rgba(0, 255, 255, 0.35)' }), stroke: new Stroke({ color: '#00FFFF', width: 3 }) }); // Cyan
    } else {
      baseStyle = new Style({ image: new CircleStyle({ radius: 8, fill: new Fill({ color: '#FF3366' }), stroke: new Stroke({ color: '#FFF', width: 2 }) }) }); // Pinkish Red
    }
  }

  // Highlight low health
  if (isLowHealth) {
    if (Array.isArray(baseStyle)) {
        baseStyle.unshift(new Style({ stroke: new Stroke({ color: 'rgba(255, 0, 0, 0.6)', width: 12 }) }));
    } else if (geomType === 'Point') {
        baseStyle = [new Style({
          image: new CircleStyle({ radius: 12, fill: new Fill({ color: 'rgba(255,0,0,0.4)' }) })
        }), baseStyle];
    } else {
        baseStyle = [new Style({ stroke: new Stroke({ color: 'rgba(255,0,0,0.8)', width: 6 }) }), baseStyle];
    }
  }

  return baseStyle;
};

const selectedFeatureStyle = new Style({
  fill: new Fill({ color: 'rgba(255, 165, 0, 0.3)' }),
  stroke: new Stroke({ color: '#ffa500', width: 4 }), // Orange Highlight
  image: new CircleStyle({
    radius: 8,
    fill: new Fill({ color: '#ffa500' }),
    stroke: new Stroke({ color: '#fff', width: 2 })
  })
});

export default function MapCanvas({ isMonitoringMode = false }: { isMonitoringMode?: boolean }) {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstance = useRef<Map | null>(null);
  const vectorSource = useRef<VectorSource>(new VectorSource());
  const measureTooltipElement = useRef<HTMLDivElement | null>(null);
  const measureTooltip = useRef<Overlay | null>(null);

  const baseMap = useMapStore((state) => state.baseMap);
  const { editingState, addFeature, deleteFeature, setSelectedFeature, features, events } = useWorkspaceStore();
  const activeLayerId = useLayerStore((state) => state.activeLayerId);
  const layerStoreLayers = useLayerStore((state) => state.layers);

  
  // Blinking Critical Overlays
  useEffect(() => {
    if (!isMonitoringMode || !mapInstance.current) return;
    const map = mapInstance.current;
    
    // Clear old monitoring overlays
    const overlaysToRemove = [];
    map.getOverlays().forEach(o => {
      if (o.get('isCriticalOverlay')) overlaysToRemove.push(o);
    });
    overlaysToRemove.forEach(o => map.removeOverlay(o));

    const criticalEvents = events?.filter(e => e.event_type === 'CRITICAL_ASSET_RISK' && !e.resolved) || [];
    const criticalAssetIds = criticalEvents.map(e => e.asset_id);

    const format = new GeoJSON();
    features.forEach(f => {
      if (criticalAssetIds.includes(f.properties?.asset_id)) {
        const geom = format.readGeometry(f.geometry, { dataProjection: 'EPSG:4326', featureProjection: 'EPSG:3857' });
        // get center or closest point
        let coord;
        if (geom.getType() === 'Point') {
          coord = (geom as any).getCoordinates();
        } else {
          coord = geom.getExtent() ? [ (geom.getExtent()[0] + geom.getExtent()[2])/2, (geom.getExtent()[1] + geom.getExtent()[3])/2 ] : null;
        }

        if (coord) {
          const el = document.createElement('div');
          el.className = 'w-6 h-6 bg-red-600 rounded-full animate-ping opacity-75';
          el.style.border = '2px solid red';
          const overlay = new Overlay({
            position: coord,
            positioning: 'center-center',
            element: el,
            stopEvent: false
          });
          overlay.set('isCriticalOverlay', true);
          map.addOverlay(overlay);
        }
      }
    });

  }, [isMonitoringMode, events, features]);

  // Init Map
  useEffect(() => {
    if (!mapRef.current) return;

    const baseLayer = new TileLayer({
      source: getBaseMapSource(baseMap)
    });

    const vectorLayer = new VectorLayer({
      source: vectorSource.current,
      style: defaultFeatureStyle
    });

    const map = new Map({
      target: mapRef.current,
      layers: [baseLayer, vectorLayer],
      view: new View({
        center: fromLonLat([13.1913, 32.8872]),
        zoom: 12
      })
    });

    mapInstance.current = map;

    return () => {
      map.setTarget(undefined);
    };
  }, []);

  // Watch base map changing
  useEffect(() => {
    if (mapInstance.current) {
      const layers = mapInstance.current.getLayers().getArray();
      if (layers.length > 0) {
        (layers[0] as TileLayer<any>).setSource(getBaseMapSource(baseMap));
      }
    }
  }, [baseMap]);

  // Sync features
  useEffect(() => {
    if (!mapInstance.current) return;
    vectorSource.current.clear();
    
    const visibleLayerIds = layerStoreLayers.filter(l => l.visible).map(l => l.id);

    const geojsonFormat = new GeoJSON();
    const olFeatures = features.filter(f => visibleLayerIds.includes(f.properties.layerId)).map(f => {
      const feat = geojsonFormat.readFeature(f);
      return feat;
    });

    vectorSource.current.addFeatures(olFeatures.flat());
  }, [features, layerStoreLayers]);

  // Handle Editing Interactions
  useEffect(() => {
    if (!mapInstance.current) return;
    const map = mapInstance.current;

    const interactionsToRemove = map.getInteractions().getArray().filter(
      i => i instanceof Draw || i instanceof Modify || i instanceof Select || i instanceof Snap
    );
    interactionsToRemove.forEach(i => map.removeInteraction(i));

    map.getOverlays().clear();

    const createMeasureTooltip = () => {
      if (measureTooltipElement.current && measureTooltipElement.current.parentNode) {
        measureTooltipElement.current.parentNode.removeChild(measureTooltipElement.current);
      }
      measureTooltipElement.current = document.createElement('div');
      measureTooltipElement.current.className = 'bg-gray-900 text-white px-2 py-1 rounded shadow-lg text-sm font-bold pointer-events-none mt-4 border border-indigo-500';
      measureTooltip.current = new Overlay({
        element: measureTooltipElement.current,
        offset: [0, -15],
        positioning: 'bottom-center'
      });
      map.addOverlay(measureTooltip.current);
    };

    if (editingState === 'inspect-coordinate') {
      const clickHandler = (e: any) => {
        const coords = toLonLat(e.coordinate);
        alert(`الإحداثيات: ${coords[1].toFixed(5)}N, ${coords[0].toFixed(5)}E`);
      };
      map.on('singleclick', clickHandler);
      return () => map.un('singleclick', clickHandler);
    }

    if (editingState === 'delete') {
      const selectDelete = new Select({ style: selectedFeatureStyle });
      map.addInteraction(selectDelete);
      selectDelete.on('select', (e) => {
        if (e.selected.length > 0) {
          const feature = e.selected[0];
          const id = feature.getId();
          if (id) {
            deleteFeature(id as string);
          }
          selectDelete.getFeatures().clear();
        }
      });
      return;
    }

    if (editingState === 'idle') {
      const select = new Select({ style: selectedFeatureStyle });
      map.addInteraction(select);
      select.on('select', (e) => {
        if (e.selected.length > 0) {
          const feature = e.selected[0];
          setSelectedFeature(feature.getId() as string);
        } else {
          setSelectedFeature(null);
        }
      });
      return;
    }

    if (editingState === 'modify') {
      const modify = new Modify({ source: vectorSource.current });
      map.addInteraction(modify);
      return;
    }

    if (['polygon', 'line', 'point', 'measure-distance', 'measure-area'].includes(editingState)) {
      if (!activeLayerId && !editingState.startsWith('measure')) {
        alert('الرجاء تحديد طبقة نشطة للرسم عليها');
        return;
      }

      let type: 'Polygon' | 'LineString' | 'Point' = 'Polygon';
      if (editingState === 'line' || editingState === 'measure-distance') type = 'LineString';
      if (editingState === 'point') type = 'Point';

      const draw = new Draw({
        source: vectorSource.current,
        type: type,
        style: new Style({
          fill: new Fill({ color: 'rgba(255, 255, 255, 0.2)' }),
          stroke: new Stroke({ color: 'rgba(0, 0, 0, 0.5)', lineDash: [10, 10], width: 2 }),
          image: new CircleStyle({ radius: 5, stroke: new Stroke({ color: 'rgba(0, 0, 0, 0.7)' }), fill: new Fill({ color: 'rgba(255, 255, 255, 0.2)' }) })
        })
      });

      let listener: any;
      draw.on('drawstart', (evt) => {
        const sketch = evt.feature;
        if (editingState.startsWith('measure')) {
          createMeasureTooltip();
          listener = sketch.getGeometry()?.on('change', (e) => {
            const geom = e.target;
            let output = '';
            let tooltipCoord = (evt as any).coordinate;
            if (geom instanceof Polygon) {
              output = formatArea(geom);
              tooltipCoord = geom.getInteriorPoint().getCoordinates();
            } else if (geom instanceof LineString) {
              output = formatLength(geom);
              tooltipCoord = geom.getLastCoordinate();
            }
            if (measureTooltipElement.current) {
              measureTooltipElement.current.innerHTML = output;
            }
            if (measureTooltip.current) {
              measureTooltip.current.setPosition(tooltipCoord);
            }
          });
        }
      });

      draw.on('drawend', (event) => {
        if (measureTooltipElement.current && measureTooltipElement.current.parentNode) {
            measureTooltipElement.current.parentNode.removeChild(measureTooltipElement.current);
            setTimeout(createMeasureTooltip, 0); // clear
        }

        if (editingState.startsWith('measure')) return;

        const feature = event.feature;
        const id = 'asset-' + Date.now();
        feature.setId(id);
        
        let predictedType = 'Sensor';
        if (type === 'Polygon') predictedType = 'Reservoir';
        if (type === 'LineString') predictedType = 'Pipeline';

        const geojson = new GeoJSON().writeFeatureObject(feature);
        
        addFeature({
          type: 'Feature',
          id: id,
          geometry: geojson.geometry,
          properties: {
            asset_id: id,
            asset_type: predictedType,
            asset_name: 'أصل جديد',
            status: 'Active',
            health_score: 100,
            installation_date: new Date().toISOString().split('T')[0],
            department_owner: 'إدارة البنية التحتية',
            layerId: activeLayerId!
          }
        });
        
        setTimeout(() => {
          vectorSource.current.removeFeature(feature); 
        }, 10);
      });

      map.addInteraction(draw);
      map.addInteraction(new Snap({ source: vectorSource.current }));
    }
  }, [editingState, addFeature, deleteFeature, setSelectedFeature, activeLayerId]);

  return <div dir="ltr" ref={mapRef} className="w-full h-full bg-gray-50 dark:bg-gray-900" />;
}
