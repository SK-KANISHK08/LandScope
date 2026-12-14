import React, { useEffect, useState } from 'react';
import { Trees, AlertTriangle } from 'lucide-react';
import api from '../services/api';
import { useProject } from '../context/ProjectContext';

export const EnvironmentalAnalysisPage: React.FC = () => {
  const { selectedProject } = useProject();
  const [envData, setEnvData] = useState<any>(null);

  useEffect(() => {
    if (!selectedProject) return;
    api.get(`/risk/environmental/${selectedProject.id}`).then((res) => setEnvData(res.data));
  }, [selectedProject]);

  if (!selectedProject) {
    return <div className="p-6 bg-white border rounded-lg text-xs text-slate-600">Select an active project first.</div>;
  }

  return (
    <div className="space-y-5 text-xs">
      <div className="bg-blue-50 border border-blue-200 text-blue-900 p-3.5 rounded-md flex items-center justify-between">
        <span>{envData?.advisory_note}</span>
        <span className="font-bold shrink-0 ml-3">Detected Zones: {envData?.total_environmental_zones ?? 0}</span>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
        <div className="p-4 border-b border-slate-200 font-bold text-sm text-slate-900 flex items-center gap-1.5">
          <Trees className="w-4 h-4 text-green-700" /> GIS Environmental & Hydrological Overlay Matrix
        </div>
        <table className="w-full text-left">
          <thead className="bg-slate-100 text-slate-700">
            <tr>
              <th className="p-3">Affected Location / Feature</th>
              <th className="p-3">Impact Category</th>
              <th className="p-3">Severity</th>
              <th className="p-3">Related Parcels</th>
              <th className="p-3">Intersecting Scenarios</th>
              <th className="p-3">Source Dataset</th>
              <th className="p-3">Required Review</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {(envData?.findings || []).map((f: any) => (
              <tr key={f.id}>
                <td className="p-3 font-bold text-slate-900">{f.affected_location}</td>
                <td className="p-3">{f.impact_category}</td>
                <td className="p-3">
                  <span className="px-2 py-0.5 rounded bg-red-100 text-red-800 font-bold text-[11px] inline-flex items-center gap-1">
                    <AlertTriangle className="w-3 h-3" /> {f.severity}
                  </span>
                </td>
                <td className="p-3">{f.related_parcels?.length ? f.related_parcels.join(', ') : 'Buffer Zone Proximity'}</td>
                <td className="p-3 font-semibold text-blue-700">
                  {f.intersecting_scenarios?.length ? f.intersecting_scenarios.join(', ') : 'None simulated'}
                </td>
                <td className="p-3 text-slate-600">{f.source_dataset}</td>
                <td className="p-3 text-slate-800">{f.required_review}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};