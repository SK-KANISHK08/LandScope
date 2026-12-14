import React, { useEffect, useState } from 'react';
import { Navigation, Plus, Trash2, Sliders, Award, AlertCircle, CheckCircle2 } from 'lucide-react';
import api from '../services/api';
import { useProject } from '../context/ProjectContext';
import { useAuth } from '../context/AuthContext';
import { GisMapViewer } from '../components/map/GisMapViewer';
import { buildLocalCorridorBuffer } from '../utils/turfHelpers';

export const RouteSimulatorPage: React.FC = () => {
  const { selectedProject } = useProject();
  const { hasRole } = useAuth();
  const canPlan = hasRole(['Administrator', 'Project Planner']);

  const [gisData, setGisData] = useState<any>(null);
  const [scenarios, setScenarios] = useState<any[]>([]);
  const [comparison, setComparison] = useState<any>(null);

  // Waypoint & Geocoding state
  const [startQuery, setStartQuery] = useState('');
  const [destQuery, setDestQuery] = useState('');
  const [viaQuery, setViaQuery] = useState('');
  const [waypoints, setWaypoints] = useState<{ label: string; lat: number; lng: number }[]>([]);
  const [altIndex, setAltIndex] = useState(0);
  const [corridorWidth, setCorridorWidth] = useState(60);
  const [routeName, setRouteName] = useState('Alignment Option 1');
  const [scenarioCode, setScenarioCode] = useState('Scenario A');

  const [calculatedRoute, setCalculatedRoute] = useState<any>(null);
  const [activeBuffer, setActiveBuffer] = useState<any>(null);
  const [loadingRoute, setLoadingRoute] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  // Decision priority weights
  const [weights, setWeights] = useState({
    lower_residential_impact: 0.25,
    lower_agricultural_impact: 0.15,
    lower_estimated_cost: 0.20,
    shorter_route: 0.10,
    lower_environmental_impact: 0.15,
    lower_document_risk: 0.15,
  });

  const loadProjectRoutingData = async () => {
    if (!selectedProject) return;
    setCalculatedRoute(null);
    setActiveBuffer(null);
    setError('');
    setNotice('');

    const [gisRes, simRes] = await Promise.all([
      api.get(`/gis/layers?project_id=${selectedProject.id}`),
      api.get(`/simulation/project/${selectedProject.id}`),
    ]);

    setGisData(gisRes.data);
    setScenarios(simRes.data);
    setCorridorWidth(selectedProject.corridor_width_m || 45);

    if (selectedProject.location) {
      const loc = selectedProject.location;
      setStartQuery(loc.start_location_name);
      setDestQuery(loc.destination_location_name);
      setWaypoints([
        { label: loc.start_location_name, lat: loc.start_lat, lng: loc.start_lng },
        { label: loc.destination_location_name, lat: loc.dest_lat, lng: loc.dest_lng },
      ]);
    }
  };

  useEffect(() => {
    loadProjectRoutingData();
  }, [selectedProject]);

  const handleGeocode = async (query: string, position: 'start' | 'via' | 'dest') => {
    setError('');
    try {
      const res = await api.post('/routes/geocode', { query });
      const top = res.data.results[0];
      const point = { label: top.display_name, lat: top.lat, lng: top.lng };
      setWaypoints((prev) => {
        if (position === 'start') {
          return prev.length >= 2 ? [point, ...prev.slice(1)] : [point];
        }
        if (position === 'dest') {
          return prev.length >= 2 ? [...prev.slice(0, -1), point] : [...prev, point];
        }
        // Insert intermediate via point before destination
        if (prev.length >= 2) {
          return [...prev.slice(0, -1), point, prev[prev.length - 1]];
        }
        return [...prev, point];
      });
      setNotice(`Resolved: ${top.display_name} (${top.lat}, ${top.lng})`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Geocoding failed.');
    }
  };

  const handleCalculateRoute = async () => {
    if (waypoints.length < 2) {
      setError('Specify at least a start location and destination.');
      return;
    }
    setLoadingRoute(true);
    setError('');
    try {
      const res = await api.post('/routes/calculate', {
        waypoints: waypoints.map((w) => [w.lat, w.lng]),
        alternative_index: altIndex,
      });
      setCalculatedRoute(res.data);
      setActiveBuffer(buildLocalCorridorBuffer(res.data.geometry, corridorWidth));
      setNotice(
        `OSRM Route Computed: ${res.data.distance_km} km (${res.data.duration_minutes} mins) via ${res.data.routing_source}.`
      );
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'OSRM road routing unavailable.');
    } finally {
      setLoadingRoute(false);
    }
  };

  const handleSaveAndSimulate = async () => {
    if (!selectedProject || !calculatedRoute) return;
    setError('');
    try {
      const savedRes = await api.post('/routes/save', {
        project_id: selectedProject.id,
        route_name: `${scenarioCode} - ${routeName}`,
        routing_source: calculatedRoute.routing_source,
        distance_type: calculatedRoute.distance_type,
        distance_km: calculatedRoute.distance_km,
        duration_minutes: calculatedRoute.duration_minutes,
        corridor_width_m: Number(corridorWidth),
        route_geojson: calculatedRoute.geometry,
      });

      const simRes = await api.post('/simulation/create', {
        project_id: selectedProject.id,
        route_id: savedRes.data.id,
        scenario_code: scenarioCode,
        scenario_title: routeName,
        corridor_width_m: Number(corridorWidth),
      });

      setActiveBuffer(simRes.data.corridor_buffer_geojson);
      setNotice(`${scenarioCode} saved and spatial parcel intersection computed (${simRes.data.affected_parcel_count} parcels affected).`);
      await loadProjectRoutingData();
      handleRunComparison();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to save or simulate corridor.');
    }
  };

  const handleRunComparison = async () => {
    if (!selectedProject) return;
    const res = await api.post('/simulation/compare', {
      project_id: selectedProject.id,
      weights,
    });
    setComparison(res.data);
    setScenarios(res.data.ranked_scenarios || []);
  };

  if (!selectedProject) {
    return <div className="p-6 bg-white border rounded-lg text-xs text-slate-600">Select an active project first.</div>;
  }

  return (
    <div className="space-y-5">
      {error && (
        <div className="p-3 bg-red-50 border border-red-200 text-red-800 text-xs rounded flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div className="p-3 bg-green-50 border border-green-200 text-green-800 text-xs rounded flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Routing & Geocoding Controls */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 bg-white border border-slate-200 rounded-lg p-4 space-y-3 text-xs">
          <div className="font-bold text-sm text-slate-900 flex items-center gap-1.5">
            <Navigation className="w-4 h-4 text-blue-600" /> Road-Network Route & Corridor Builder
          </div>

          <div className="space-y-2">
            <div>
              <label className="font-semibold block mb-1">Start Location (Nominatim Geocoder)</label>
              <div className="flex gap-1.5">
                <input value={startQuery} onChange={(e) => setStartQuery(e.target.value)} className="flex-1 border border-slate-300 rounded px-2.5 py-1.5" />
                <button type="button" onClick={() => handleGeocode(startQuery, 'start')} className="px-2.5 py-1.5 bg-slate-800 text-white rounded">Resolve</button>
              </div>
            </div>

            <div>
              <label className="font-semibold block mb-1">Intermediate Waypoint (Optional Bypass Town/Junction)</label>
              <div className="flex gap-1.5">
                <input
                  placeholder="e.g. Ponneri, Tamil Nadu or Minjur, Tamil Nadu"
                  value={viaQuery}
                  onChange={(e) => setViaQuery(e.target.value)}
                  className="flex-1 border border-slate-300 rounded px-2.5 py-1.5"
                />
                <button type="button" onClick={() => handleGeocode(viaQuery, 'via')} className="px-2.5 py-1.5 bg-slate-700 text-white rounded inline-flex items-center gap-1">
                  <Plus className="w-3.5 h-3.5" /> Add Via
                </button>
              </div>
            </div>

            <div>
              <label className="font-semibold block mb-1">Destination Location</label>
              <div className="flex gap-1.5">
                <input value={destQuery} onChange={(e) => setDestQuery(e.target.value)} className="flex-1 border border-slate-300 rounded px-2.5 py-1.5" />
                <button type="button" onClick={() => handleGeocode(destQuery, 'dest')} className="px-2.5 py-1.5 bg-slate-800 text-white rounded">Resolve</button>
              </div>
            </div>
          </div>

          {/* Active Waypoints List */}
          <div className="bg-slate-50 border border-slate-200 rounded p-2.5 space-y-1">
            <div className="font-semibold text-[11px] text-slate-600">Ordered Route Waypoints:</div>
            {waypoints.map((wp, i) => (
              <div key={i} className="flex justify-between items-center text-[11px]">
                <span className="truncate pr-2">{i + 1}. {wp.label} ({wp.lat}, {wp.lng})</span>
                {waypoints.length > 2 && i > 0 && i < waypoints.length - 1 && (
                  <button onClick={() => setWaypoints(waypoints.filter((_, idx) => idx !== i))} className="text-red-600">
                    <Trash2 className="w-3 h-3" />
                  </button>
                )}
              </div>
            ))}
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="font-semibold block mb-1">OSRM Alternative Index</label>
              <select value={altIndex} onChange={(e) => setAltIndex(Number(e.target.value))} className="w-full border border-slate-300 rounded p-1.5">
                <option value={0}>Primary Road Route (0)</option>
                <option value={1}>Alternative Road Route (1)</option>
                <option value={2}>Alternative Road Route (2)</option>
              </select>
            </div>
            <div>
              <label className="font-semibold block mb-1">Corridor Buffer Width (m)</label>
              <input
                type="number"
                min={10}
                max={500}
                value={corridorWidth}
                onChange={(e) => setCorridorWidth(Number(e.target.value))}
                className="w-full border border-slate-300 rounded p-1.5"
              />
            </div>
          </div>

          <button
            type="button"
            onClick={handleCalculateRoute}
            disabled={loadingRoute}
            className="w-full py-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded"
          >
            {loadingRoute ? 'Querying OSRM Road Network...' : 'Calculate Road-Network Route'}
          </button>

          {calculatedRoute && canPlan && (
            <div className="pt-3 border-t border-slate-200 space-y-2">
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="font-semibold block mb-1">Scenario Slot</label>
                  <select value={scenarioCode} onChange={(e) => setScenarioCode(e.target.value)} className="w-full border border-slate-300 rounded p-1.5">
                    <option value="Scenario A">Scenario A</option>
                    <option value="Scenario B">Scenario B</option>
                    <option value="Scenario C">Scenario C</option>
                  </select>
                </div>
                <div>
                  <label className="font-semibold block mb-1">Alignment Label</label>
                  <input value={routeName} onChange={(e) => setRouteName(e.target.value)} className="w-full border border-slate-300 rounded p-1.5" />
                </div>
              </div>
              <button
                type="button"
                onClick={handleSaveAndSimulate}
                className="w-full py-2 bg-green-600 hover:bg-green-700 text-white font-semibold rounded"
              >
                Save Route & Run Spatial Parcel Intersection
              </button>
            </div>
          )}
        </div>

        {/* Interactive Corridor Map */}
        <div className="lg:col-span-7 h-[520px]">
          <GisMapViewer
            gisData={gisData}
            visibleLayers={{ cadastral_parcels: true, environmental_zones: true, proposed_routes: true }}
            selectedParcelId={null}
            onSelectParcel={() => {}}
            highlightedRouteGeojson={calculatedRoute?.geometry}
            corridorBufferGeojson={activeBuffer}
          />
        </div>
      </div>

      {/* Configurable Decision Priority Weights */}
      <div className="bg-white border border-slate-200 rounded-lg p-4 text-xs space-y-3">
        <div className="flex justify-between items-center">
          <div className="font-bold text-slate-900 flex items-center gap-1.5">
            <Sliders className="w-4 h-4 text-blue-600" /> Configurable Multi-Criteria Decision Weights
          </div>
          <button onClick={handleRunComparison} className="px-3.5 py-1.5 bg-slate-900 text-white font-semibold rounded">
            Recalculate Scenario Scores
          </button>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
          {[
            ['lower_residential_impact', 'Lower Residential Impact'],
            ['lower_agricultural_impact', 'Lower Agricultural Impact'],
            ['lower_estimated_cost', 'Lower Estimated Cost'],
            ['shorter_route', 'Shorter Route Length'],
            ['lower_environmental_impact', 'Lower Environmental Overlap'],
            ['lower_document_risk', 'Lower Document Risk'],
          ].map(([key, label]) => (
            <div key={key}>
              <label className="block text-[11px] font-medium text-slate-600 mb-1">{label}</label>
              <input
                type="number"
                step="0.05"
                min="0"
                max="1"
                value={(weights as any)[key]}
                onChange={(e) => setWeights({ ...weights, [key]: Number(e.target.value) })}
                className="w-full border border-slate-300 rounded p-1.5"
              />
            </div>
          ))}
        </div>

        {comparison?.advisory_note && (
          <div className="p-3 bg-blue-50 border border-blue-200 text-blue-900 rounded flex items-start gap-2">
            <Award className="w-4 h-4 text-blue-700 shrink-0 mt-0.5" />
            <span>{comparison.advisory_note}</span>
          </div>
        )}
      </div>

      {/* Scenario A / B / C Comparison Matrix */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
        <div className="p-4 border-b border-slate-200 font-bold text-sm text-slate-900">
          Alternative Route Scenario Comparison Matrix
        </div>
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-100 text-slate-700">
            <tr>
              <th className="p-3">Scenario</th>
              <th className="p-3">Route Length</th>
              <th className="p-3">Affected Parcels</th>
              <th className="p-3">Affected Area (ha)</th>
              <th className="p-3">Residential</th>
              <th className="p-3">Agricultural</th>
              <th className="p-3">Env. Overlaps</th>
              <th className="p-3">Doc Risks</th>
              <th className="p-3">Est. Cost (₹ Cr)</th>
              <th className="p-3">Weighted Score</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {scenarios.length === 0 ? (
              <tr>
                <td colSpan={10} className="p-4 text-center text-slate-500">
                  No scenarios simulated yet. Calculate a road route above and save it as Scenario A, B, or C.
                </td>
              </tr>
            ) : (
              scenarios.map((sc) => (
                <tr
                  key={sc.id}
                  onClick={() => {
                    setCalculatedRoute({ geometry: sc.route_geojson });
                    setActiveBuffer(sc.corridor_buffer_geojson);
                  }}
                  className="hover:bg-blue-50/40 cursor-pointer"
                >
                  <td className="p-3 font-bold text-blue-700">{sc.scenario_code}: {sc.scenario_title}</td>
                  <td className="p-3">{sc.route_length_km} km</td>
                  <td className="p-3 font-semibold">{sc.affected_parcel_count}</td>
                  <td className="p-3">{sc.affected_area_ha} ha</td>
                  <td className="p-3">{sc.residential_parcel_count}</td>
                  <td className="p-3">{sc.agricultural_parcel_count}</td>
                  <td className="p-3">{sc.environmental_overlap_count}</td>
                  <td className="p-3">{sc.document_risk_count}</td>
                  <td className="p-3">₹{sc.estimated_acquisition_cost_cr} Cr</td>
                  <td className="p-3">
                    <span className="px-2.5 py-1 rounded-full bg-blue-600 text-white font-bold">
                      {sc.overall_score} / 100
                    </span>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};