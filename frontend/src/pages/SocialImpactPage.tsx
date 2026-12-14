import React, { useEffect, useState } from 'react';
import { Users, Home, Sprout, AlertCircle } from 'lucide-react';
import api from '../services/api';
import { useProject } from '../context/ProjectContext';

export const SocialImpactPage: React.FC = () => {
  const { selectedProject } = useProject();
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    if (!selectedProject) return;
    api.get(`/risk/social-impact/${selectedProject.id}`).then((res) => setData(res.data));
  }, [selectedProject]);

  if (!selectedProject) {
    return <div className="p-6 bg-white border rounded-lg text-xs text-slate-600">Select an active project first.</div>;
  }

  return (
    <div className="space-y-5 text-xs">
      <div className="bg-amber-50 border border-amber-200 text-amber-900 p-3.5 rounded-md flex items-start gap-2">
        <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
        <span>{data?.advisory_note}</span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <div className="flex items-center justify-between text-slate-500">
            <span>Affected Residential Parcels</span>
            <Home className="w-4 h-4 text-red-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">{data?.affected_residential_parcels ?? 0}</div>
          <div className="text-slate-500 mt-1">{data?.residential_area_acres ?? 0} acres</div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <div className="flex items-center justify-between text-slate-500">
            <span>Affected Agricultural Parcels</span>
            <Sprout className="w-4 h-4 text-orange-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">{data?.affected_agricultural_parcels ?? 0}</div>
          <div className="text-slate-500 mt-1">{data?.agricultural_area_acres ?? 0} acres</div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <div className="flex items-center justify-between text-slate-500">
            <span>Indicative Affected Households</span>
            <Users className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">{data?.estimated_affected_households ?? 0}</div>
          <div className="text-slate-500 mt-1">Screening estimate for R&R planning</div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <div className="text-slate-500">Livelihood Impact Level</div>
          <div className="text-2xl font-bold text-orange-700 mt-2">{data?.livelihood_impact_level || 'MODERATE'}</div>
          <div className="text-slate-500 mt-1">Scope: {data?.analysis_scope}</div>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-2">
        <h2 className="text-sm font-bold text-slate-900">Locations Requiring Statutory Social Impact & Rehabilitation Assessment</h2>
        {(data?.rehabilitation_zones || []).length === 0 ? (
          <div className="text-slate-500">No residential or agricultural parcel overlaps recorded yet.</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2 pt-1">
            {data.rehabilitation_zones.map((zone: string, idx: number) => (
              <div key={idx} className="p-2.5 bg-slate-50 border border-slate-200 rounded font-medium text-slate-800">
                {zone}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};