import React, { useEffect, useState } from 'react';
import { ReactFlow, Background, Controls, MiniMap } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { AlertTriangle, Network } from 'lucide-react';
import api from '../services/api';
import { useProject } from '../context/ProjectContext';

export const LandIntelligencePage: React.FC = () => {
  const { selectedProject } = useProject();
  const [graphData, setGraphData] = useState<any>({ nodes: [], edges: [], anomalies: [] });
  const [parcels, setParcels] = useState<any[]>([]);
  const [selectedParcelId, setSelectedParcelId] = useState<string>('');

  useEffect(() => {
    if (!selectedProject) return;
    api.get(`/parcels?project_id=${selectedProject.id}`).then((res) => setParcels(res.data));
  }, [selectedProject]);

  useEffect(() => {
    if (!selectedProject) return;
    const url = selectedParcelId
      ? `/parcels/${selectedParcelId}/relationships`
      : `/parcels/project/${selectedProject.id}/graph`;
    api.get(url).then((res) => {
      const styledNodes = (res.data.nodes || []).map((n: any) => ({
        ...n,
        data: {
          ...n.data,
          label: (
            <div className="text-left">
              <div className="font-bold text-[11px]">{n.data.label}</div>
              <div className="text-[9px] text-slate-500">{n.data.sublabel}</div>
            </div>
          ),
        },
        style: {
          border: n.data.risk === 'HIGH' ? '2px solid #dc2626' : n.data.risk === 'MEDIUM' ? '2px solid #ea580c' : '1px solid #94a3b8',
          borderRadius: '6px',
          background: '#ffffff',
          padding: '6px 10px',
          width: 205,
        },
      }));
      setGraphData({ ...res.data, nodes: styledNodes });
    });
  }, [selectedProject, selectedParcelId]);

  if (!selectedProject) {
    return <div className="p-6 bg-white border rounded-lg text-xs text-slate-600">Select an active project first.</div>;
  }

  return (
    <div className="space-y-5">
      <div className="bg-white p-4 rounded-lg border border-slate-200 flex flex-wrap justify-between items-center gap-3 text-xs">
        <div className="flex items-center gap-2">
          <Network className="w-4 h-4 text-blue-600" />
          <span className="font-bold text-slate-900">Entity Relationship Graph (NetworkX Engine)</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-slate-600">Focus Parcel:</span>
          <select
            value={selectedParcelId}
            onChange={(e) => setSelectedParcelId(e.target.value)}
            className="border border-slate-300 rounded px-3 py-1.5"
          >
            <option value="">All Project Parcels & Records</option>
            {parcels.map((p) => (
              <option key={p.id} value={p.id}>
                {p.parcel_code} — Survey {p.survey_number} ({p.village})
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 bg-white border border-slate-200 rounded-lg h-[500px] overflow-hidden">
          <ReactFlow nodes={graphData.nodes} edges={graphData.edges} fitView>
            <Background />
            <Controls />
            <MiniMap />
          </ReactFlow>
        </div>

        <div className="lg:col-span-4 bg-white border border-slate-200 rounded-lg p-4 space-y-3 text-xs overflow-y-auto max-h-[500px]">
          <div className="font-bold text-slate-900 flex items-center gap-1.5">
            <AlertTriangle className="w-4 h-4 text-orange-600" />
            Detected Relationship Anomalies ({graphData.anomalies?.length || 0})
          </div>
          {(graphData.anomalies || []).length === 0 ? (
            <div className="text-slate-500">No unresolved relationship conflicts detected in stored records.</div>
          ) : (
            graphData.anomalies.map((a: any, idx: number) => (
              <div key={idx} className="p-3 rounded border border-orange-200 bg-orange-50/70 space-y-1">
                <div className="font-bold text-orange-900">[{a.severity}] {a.type}</div>
                <div className="font-mono text-[11px] text-slate-700">{a.entity}</div>
                <div className="text-slate-700">{a.detail}</div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};