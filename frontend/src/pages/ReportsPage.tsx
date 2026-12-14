import React, { useEffect, useState } from 'react';
import { FileDown, FilePlus2 } from 'lucide-react';
import api from '../services/api';
import { useProject } from '../context/ProjectContext';
import { useAuth } from '../context/AuthContext';

const REPORT_TYPES = [
  'Final decision-support report',
  'Project overview',
  'Document investigation',
  'Parcel analysis',
  'GIS impact analysis',
  'Alternative route comparison',
  'Risk assessment',
  'Social impact',
  'Environmental analysis',
  'Department observations',
];

export const ReportsPage: React.FC = () => {
  const { selectedProject } = useProject();
  const { hasRole } = useAuth();
  const canGenerate = hasRole(['Administrator', 'Project Planner']);

  const [reportType, setReportType] = useState(REPORT_TYPES[0]);
  const [reports, setReports] = useState<any[]>([]);
  const [generating, setGenerating] = useState(false);

  const loadReports = () => {
    if (!selectedProject) return;
    api.get(`/reports?project_id=${selectedProject.id}`).then((res) => setReports(res.data));
  };

  useEffect(() => {
    loadReports();
  }, [selectedProject]);

  const handleGenerate = async () => {
    if (!selectedProject) return;
    setGenerating(true);
    try {
      await api.post('/reports/generate', {
        project_id: selectedProject.id,
        report_type: reportType,
      });
      loadReports();
    } finally {
      setGenerating(false);
    }
  };

  if (!selectedProject) {
    return <div className="p-6 bg-white border rounded-lg text-xs text-slate-600">Select an active project first.</div>;
  }

  return (
    <div className="space-y-5 text-xs">
      {canGenerate && (
        <div className="bg-white border border-slate-200 rounded-lg p-4 flex flex-wrap items-end gap-4">
          <div className="flex-1 min-w-[260px]">
            <label className="block font-bold text-slate-700 mb-1">Select Official Report Template</label>
            <select
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
              className="w-full border border-slate-300 rounded px-3 py-2"
            >
              {REPORT_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded"
          >
            <FilePlus2 className="w-4 h-4" />
            {generating ? 'Compiling PDF...' : 'Generate Decision-Support PDF'}
          </button>
        </div>
      )}

      <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
        <div className="p-4 border-b border-slate-200 font-bold text-sm text-slate-900">
          Generated Reports Repository ({reports.length})
        </div>
        <table className="w-full text-left">
          <thead className="bg-slate-100 text-slate-700">
            <tr>
              <th className="p-3">Report ID</th>
              <th className="p-3">Report Type</th>
              <th className="p-3">Generated At (UTC)</th>
              <th className="p-3 text-right">Download</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {reports.length === 0 ? (
              <tr>
                <td colSpan={4} className="p-4 text-center text-slate-500">
                  No PDF reports generated for this project yet.
                </td>
              </tr>
            ) : (
              reports.map((r) => (
                <tr key={r.id}>
                  <td className="p-3 font-mono font-bold text-blue-700">{r.report_code}</td>
                  <td className="p-3 font-medium text-slate-900">{r.report_type}</td>
                  <td className="p-3 text-slate-600">{r.created_at}</td>
                  <td className="p-3 text-right">
                    <a
                      href={`${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'}/reports/${r.id}/download`}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 px-3 py-1 bg-slate-800 text-white rounded font-semibold"
                    >
                      <FileDown className="w-3.5 h-3.5" /> Download PDF
                    </a>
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