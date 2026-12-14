import React, { useEffect, useState } from 'react';
import { Search, Layers, Ruler, RotateCcw, Maximize2, Upload, X } from 'lucide-react';
import api from '../services/api';
import { useProject } from '../context/ProjectContext';
import { useAuth } from '../context/AuthContext';
import { GisMapViewer } from '../components/map/GisMapViewer';

const LAYER_LIST = [
  { key: 'cadastral_parcels', label: 'Cadastral Parcel & Survey Boundaries' },
  { key: 'residential', label: 'Residential Areas' },
  { key: 'agricultural', label: 'Agricultural Areas' },
  { key: 'environmental_zones', label: 'Rivers, Lakes, Forests & Eco-Zones' },
  { key: 'proposed_routes', label: 'Proposed Acquisition Routes' },
];

export const GisMapPage: React.FC = () => {
  const { selectedProject } = useProject();
  const { hasRole } = useAuth();
  const canImport = hasRole(['Administrator', 'GIS Officer']);

  const [gisData, setGisData] = useState<any>(null);
  const [selectedParcel, setSelectedParcel] = useState<any | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [measureMode, setMeasureMode] = useState(false);
  const [resetCounter, setResetCounter] = useState(0);
  const [fullScreen, setFullScreen] = useState(false);
  const [visibleLayers, setVisibleLayers] = useState<Record<string, boolean>>({
    cadastral_parcels: true,
    residential: true,
    agricultural: true,
    environmental_zones: true,
    proposed_routes: true,
  });

  const loadGisData = () => {
    if (!selectedProject) return;
    setSelectedParcel(null);
    api.get(`/gis/layers?project_id=${selectedProject.id}`).then((res) => {
      setGisData(res.data);
    });
  };

  useEffect(() => {
    loadGisData();
  }, [selectedProject]);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProject || !searchQuery.trim()) return;
    const res = await api.get(
      `/parcels/search?project_id=${selectedProject.id}&q=${encodeURIComponent(searchQuery.trim())}`
    );
    setSearchResults(res.data);
    if (res.data.length === 1) {
      setSelectedParcel(res.data[0]);
    }
  };

  const handleGeoJsonFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !selectedProject) return;
    const text = await file.text();
    const fc = JSON.parse(text);
    await api.post('/gis/import-geojson', {
      project_id: selectedProject.id,
      feature_collection: fc,
    });
    loadGisData();
  };

  if (!selectedProject) {
    return <div className="p-6 bg-white border rounded-lg text-xs text-slate-600">Select an active project first.</div>;
  }

  return (
    <div className={fullScreen ? 'fixed inset-0 z-50 bg-white p-4 flex flex-col gap-3' : 'space-y-4'}>
      {/* Toolbar */}
      <div className="bg-white p-3 rounded-lg border border-slate-200 flex flex-wrap items-center justify-between gap-3 text-xs">
        <form onSubmit={handleSearch} className="flex items-center gap-2">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
            <input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search Survey No, Parcel ID, Village..."
              className="pl-8 pr-3 py-1.5 border border-slate-300 rounded w-64"
            />
          </div>
          <button type="submit" className="px-3 py-1.5 bg-blue-600 text-white font-semibold rounded">
            Locate
          </button>
        </form>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setMeasureMode(!measureMode)}
            className={`inline-flex items-center gap-1 px-3 py-1.5 rounded border font-medium ${
              measureMode ? 'bg-amber-500 text-white border-amber-600' : 'border-slate-300 text-slate-700'
            }`}
          >
            <Ruler className="w-3.5 h-3.5" /> {measureMode ? 'Stop Measuring' : 'Measure'}
          </button>
          <button
            onClick={() => setResetCounter((c) => c + 1)}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded border border-slate-300 text-slate-700 hover:bg-slate-50"
          >
            <RotateCcw className="w-3.5 h-3.5" /> Reset View
          </button>
          <button
            onClick={() => setFullScreen(!fullScreen)}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded border border-slate-300 text-slate-700 hover:bg-slate-50"
          >
            <Maximize2 className="w-3.5 h-3.5" /> {fullScreen ? 'Exit Fullscreen' : 'Fullscreen'}
          </button>
          {canImport && (
            <label className="inline-flex items-center gap-1 px-3 py-1.5 rounded bg-slate-800 text-white cursor-pointer font-medium">
              <Upload className="w-3.5 h-3.5" /> Import GeoJSON
              <input type="file" accept=".json,.geojson" onChange={handleGeoJsonFile} className="hidden" />
            </label>
          )}
        </div>
      </div>

      {searchResults.length > 0 && (
        <div className="bg-blue-50 border border-blue-200 p-2.5 rounded flex flex-wrap gap-2 items-center text-xs">
          <span className="font-semibold text-blue-900">Matching Parcels:</span>
          {searchResults.map((p) => (
            <button
              key={p.id}
              onClick={() => setSelectedParcel(p)}
              className="px-2.5 py-1 bg-white border border-blue-300 rounded text-blue-800 hover:bg-blue-100"
            >
              {p.parcel_code} (Survey {p.survey_number} — {p.village})
            </button>
          ))}
        </div>
      )}

      {/* Main Map & Side Controls */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 flex-1">
        <div className="lg:col-span-3 space-y-4">
          {/* Layer Control */}
          <div className="bg-white border border-slate-200 rounded-lg p-4 text-xs space-y-2.5">
            <div className="font-bold text-slate-900 flex items-center gap-1.5">
              <Layers className="w-4 h-4 text-blue-600" /> GIS Layer Visibility
            </div>
            {LAYER_LIST.map((layer) => (
              <label key={layer.key} className="flex items-center gap-2 cursor-pointer text-slate-700">
                <input
                  type="checkbox"
                  checked={visibleLayers[layer.key] !== false}
                  onChange={(e) =>
                    setVisibleLayers({ ...visibleLayers, [layer.key]: e.target.checked })
                  }
                />
                <span>{layer.label}</span>
              </label>
            ))}
          </div>

          {/* Map Legend */}
          <div className="bg-white border border-slate-200 rounded-lg p-4 text-xs space-y-2">
            <div className="font-bold text-slate-900">Map Legend</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded-xs bg-red-600 inline-block" /> High-Risk Parcel</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded-xs bg-orange-600 inline-block" /> Medium-Risk Parcel</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded-xs bg-green-600 inline-block" /> Low-Risk / Verified Parcel</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded-xs bg-sky-400 inline-block" /> Water / Ecological Zone</div>
            <div className="flex items-center gap-2"><span className="w-4 h-1 bg-blue-700 inline-block" /> Proposed Corridor Route</div>
            <p className="text-[11px] text-slate-500 pt-1">{gisData?.disclaimer}</p>
          </div>
        </div>

        <div className={selectedParcel ? 'lg:col-span-6 h-[580px]' : 'lg:col-span-9 h-[580px]'}>
          <GisMapViewer
            gisData={gisData}
            visibleLayers={visibleLayers}
            selectedParcelId={selectedParcel?.id || null}
            onSelectParcel={(props) => setSelectedParcel(props)}
            measureMode={measureMode}
            resetCounter={resetCounter}
          />
        </div>

        {/* Selected Parcel Inspector */}
        {selectedParcel && (
          <div className="lg:col-span-3 bg-white border border-slate-200 rounded-lg p-4 text-xs space-y-2.5">
            <div className="flex justify-between items-center border-b border-slate-200 pb-2">
              <span className="font-bold text-sm text-slate-900">{selectedParcel.parcel_code}</span>
              <button onClick={() => setSelectedParcel(null)} className="text-slate-400 hover:text-slate-700">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="space-y-1.5">
              <div><span className="text-slate-500">Survey / Subdiv:</span> <strong>{selectedParcel.survey_number} / {selectedParcel.subdivision_number || '—'}</strong></div>
              <div><span className="text-slate-500">Recorded Owner:</span> <strong>{Array.isArray(selectedParcel.recorded_owners) ? selectedParcel.recorded_owners.join(', ') : (selectedParcel.recorded_owners?.[0]?.recorded_name || '—')}</strong></div>
              <div><span className="text-slate-500">Village:</span> <strong>{selectedParcel.village}</strong></div>
              <div><span className="text-slate-500">Taluk / District:</span> <strong>{selectedParcel.taluk}, {selectedParcel.district}</strong></div>
              <div><span className="text-slate-500">Classification:</span> <strong>{selectedParcel.land_classification}</strong></div>
              <div><span className="text-slate-500">Land Extent:</span> <strong>{selectedParcel.land_extent_acres} Acres ({selectedParcel.land_extent_sqm} sq.m)</strong></div>
              <div><span className="text-slate-500">Document Status:</span> <strong>{selectedParcel.document_status}</strong></div>
              <div>
                <span className="text-slate-500">Risk Category:</span>{' '}
                <span className={`px-2 py-0.5 rounded font-bold text-[11px] ${
                  selectedParcel.risk_category === 'HIGH' ? 'bg-red-100 text-red-800' :
                  selectedParcel.risk_category === 'MEDIUM' ? 'bg-orange-100 text-orange-800' : 'bg-green-100 text-green-800'
                }`}>
                  {selectedParcel.risk_category}
                </span>
              </div>
              <div><span className="text-slate-500">Related Project:</span> <strong>{selectedProject.name}</strong></div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};