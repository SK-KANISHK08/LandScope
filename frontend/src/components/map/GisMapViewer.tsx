import React, { useEffect, useState } from 'react';
import {
  MapContainer, TileLayer, GeoJSON, Marker, Popup, Polyline, useMap, useMapEvents
} from 'react-leaflet';
import L from 'leaflet';
import * as turf from '@turf/turf';

// Fix default Leaflet marker icon paths in Vite
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png';
import markerIcon from 'leaflet/dist/images/marker-icon.png';
import markerShadow from 'leaflet/dist/images/marker-shadow.png';

delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
});

interface GisMapViewerProps {
  gisData: any;
  visibleLayers: Record<string, boolean>;
  selectedParcelId: number | null;
  onSelectParcel: (parcelProps: any) => void;
  highlightedRouteGeojson?: any;
  corridorBufferGeojson?: any;
  measureMode?: boolean;
  resetCounter?: number;
}

const FitProjectBounds: React.FC<{ gisData: any; resetCounter?: number }> = ({ gisData, resetCounter }) => {
  const map = useMap();

  useEffect(() => {
    if (!gisData?.location) return;
    const { start_lat, start_lng, dest_lat, dest_lng } = gisData.location;
    const bounds = L.latLngBounds(
      [start_lat, start_lng],
      [dest_lat, dest_lng]
    );
    const parcels = gisData.layers?.cadastral_parcels?.features || [];
    parcels.forEach((f: any) => {
      try {
        const layerBounds = L.geoJSON(f).getBounds();
        if (layerBounds.isValid()) bounds.extend(layerBounds);
      } catch {
        // ignore invalid geometry
      }
    });
    if (bounds.isValid()) {
      map.fitBounds(bounds, { padding: [45, 45] });
    }
  }, [gisData, resetCounter, map]);

  return null;
};

const CoordinateAndMeasureHandler: React.FC<{
  measureMode: boolean;
  measurePoints: [number, number][];
  setMeasurePoints: React.Dispatch<React.SetStateAction<[number, number][]>>;
  setCursorCoords: (coords: { lat: number; lng: number }) => void;
}> = ({ measureMode, setMeasurePoints, setCursorCoords }) => {
  useMapEvents({
    mousemove(e) {
      setCursorCoords({ lat: Number(e.latlng.lat.toFixed(5)), lng: Number(e.latlng.lng.toFixed(5)) });
    },
    click(e) {
      if (measureMode) {
        setMeasurePoints((prev) => [...prev, [e.latlng.lat, e.latlng.lng]]);
      }
    },
  });
  return null;
};

export const GisMapViewer: React.FC<GisMapViewerProps> = ({
  gisData,
  visibleLayers,
  selectedParcelId,
  onSelectParcel,
  highlightedRouteGeojson,
  corridorBufferGeojson,
  measureMode = false,
  resetCounter = 0,
}) => {
  const [baseMap, setBaseMap] = useState<'street' | 'satellite'>('street');
  const [cursorCoords, setCursorCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [measurePoints, setMeasurePoints] = useState<[number, number][]>([]);

  useEffect(() => {
    if (!measureMode) setMeasurePoints([]);
  }, [measureMode]);

  const measuredKm = React.useMemo(() => {
    if (measurePoints.length < 2) return 0;
    const line = turf.lineString(measurePoints.map(([lat, lng]) => [lng, lat]));
    return Number(turf.length(line, { units: 'kilometers' }).toFixed(3));
  }, [measurePoints]);

  const loc = gisData?.location;
  const center: [number, number] = loc ? [loc.start_lat, loc.start_lng] : [13.0827, 80.2707];

  const getParcelStyle = (feature: any) => {
    const props = feature?.properties || {};
    const isSelected = props.id === selectedParcelId;
    const risk = props.risk_category;
    const fillColor =
      risk === 'HIGH' ? '#dc2626' : risk === 'MEDIUM' ? '#ea580c' : '#16a34a';

    // Land classification filter visibility
    if (props.land_classification === 'Residential' && visibleLayers.residential === false) {
      return { opacity: 0, fillOpacity: 0 };
    }
    if (props.land_classification === 'Agricultural' && visibleLayers.agricultural === false) {
      return { opacity: 0, fillOpacity: 0 };
    }

    return {
      color: isSelected ? '#1d4ed8' : fillColor,
      weight: isSelected ? 3.5 : 2,
      fillColor,
      fillOpacity: isSelected ? 0.55 : 0.3,
    };
  };

  return (
    <div className="relative w-full h-full min-h-[540px] rounded-lg overflow-hidden border border-slate-300">
      {/* Base Map Switcher */}
      <div className="absolute top-3 right-3 z-20 bg-white/95 border border-slate-300 rounded-md shadow-sm flex overflow-hidden text-xs">
        <button
          type="button"
          onClick={() => setBaseMap('street')}
          className={`px-3 py-1.5 font-medium ${baseMap === 'street' ? 'bg-blue-600 text-white' : 'text-slate-700'}`}
        >
          Standard Street
        </button>
        <button
          type="button"
          onClick={() => setBaseMap('satellite')}
          className={`px-3 py-1.5 font-medium ${baseMap === 'satellite' ? 'bg-blue-600 text-white' : 'text-slate-700'}`}
        >
          Satellite Imagery
        </button>
      </div>

      {/* Live Coordinates & Measurement Readout */}
      <div className="absolute bottom-3 left-3 z-20 bg-slate-900/90 text-white px-3 py-1.5 rounded text-[11px] font-mono flex items-center gap-4">
        <span>
          {cursorCoords ? `Lat: ${cursorCoords.lat}, Lng: ${cursorCoords.lng}` : 'Move cursor over map'}
        </span>
        {measureMode && (
          <span className="text-amber-300 font-semibold">
            Measured Distance: {measuredKm} km ({measurePoints.length} pts)
          </span>
        )}
      </div>

      <MapContainer center={center} zoom={11} className="w-full h-full">
        {baseMap === 'street' ? (
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
        ) : (
          <TileLayer
            attribution='Tiles &copy; Esri &mdash; Source: Esri, Maxar, Earthstar Geographics'
            url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
          />
        )}

        <FitProjectBounds gisData={gisData} resetCounter={resetCounter} />
        <CoordinateAndMeasureHandler
          measureMode={measureMode}
          measurePoints={measurePoints}
          setMeasurePoints={setMeasurePoints}
          setCursorCoords={setCursorCoords}
        />

        {/* Start & Destination Markers */}
        {loc && (
          <>
            <Marker position={[loc.start_lat, loc.start_lng]}>
              <Popup>
                <strong>Start Location:</strong><br />{loc.start_name}
              </Popup>
            </Marker>
            <Marker position={[loc.dest_lat, loc.dest_lng]}>
              <Popup>
                <strong>Destination Location:</strong><br />{loc.dest_name}
              </Popup>
            </Marker>
          </>
        )}

        {/* Cadastral Parcels Layer (Keyed by project_id so switching projects cleanly replaces layers) */}
        {visibleLayers.cadastral_parcels !== false && gisData?.layers?.cadastral_parcels && (
          <GeoJSON
            key={`parcels-${gisData.project_id}-${selectedParcelId}`}
            data={gisData.layers.cadastral_parcels}
            style={getParcelStyle}
            onEachFeature={(feature, layer) => {
              layer.on('click', () => {
                onSelectParcel(feature.properties);
              });
            }}
          />
        )}

        {/* Environmental & Water Bodies Layer */}
        {visibleLayers.environmental_zones !== false && gisData?.layers?.environmental_zones && (
          <GeoJSON
            key={`env-${gisData.project_id}`}
            data={gisData.layers.environmental_zones}
            style={{ color: '#0284c7', weight: 2, fillColor: '#38bdf8', fillOpacity: 0.35, dashArray: '4 4' }}
          />
        )}

        {/* Saved Proposed Routes Layer */}
        {visibleLayers.proposed_routes !== false && gisData?.layers?.proposed_routes && (
          <GeoJSON
            key={`routes-${gisData.project_id}`}
            data={gisData.layers.proposed_routes}
            style={{ color: '#1d4ed8', weight: 4 }}
          />
        )}

        {/* Active Simulated Route & Corridor Buffer */}
        {highlightedRouteGeojson && (
          <GeoJSON
            key={`sim-route-${JSON.stringify(highlightedRouteGeojson).length}`}
            data={highlightedRouteGeojson}
            style={{ color: '#2563eb', weight: 5 }}
          />
        )}
        {corridorBufferGeojson && (
          <GeoJSON
            key={`sim-buf-${JSON.stringify(corridorBufferGeojson).length}`}
            data={corridorBufferGeojson}
            style={{ color: '#7c3aed', weight: 2, fillColor: '#8b5cf6', fillOpacity: 0.25 }}
          />
        )}

        {/* Measurement Line */}
        {measurePoints.length > 1 && (
          <Polyline positions={measurePoints} pathOptions={{ color: '#f59e0b', weight: 3, dashArray: '6 6' }} />
        )}
      </MapContainer>
    </div>
  );
};