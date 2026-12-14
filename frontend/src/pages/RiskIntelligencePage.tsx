import React, { useEffect, useState } from 'react';
import { ShieldAlert, CheckSquare, RefreshCw, Cpu } from 'lucide-react';
import api from '../services/api';
import { useProject } from '../context/ProjectContext';

export const RiskIntelligencePage: React.FC = () => {
  const { selectedProject } = useProject();
  const [riskData, setRiskData] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const runAnalysis = () => {
    if (!selectedProject) return;
    setLoading(true);
    api
      .post('/risk/analyse', { project_id: selectedProject.id })
      .then((res) => setRiskData(res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    runAnalysis();
  }, [selectedProject]);

  if (!selectedProject) {
    return <div className="p-6 bg-white border rounded-lg text-xs text-slate-600">Select an active project first.</div>;
  }

  const badgeTone =
    riskData?.risk_category === 'HIGH'
      ? 'bg-red-100 text-red-800 border-red-300'
      : riskData?.risk_category === 'MEDIUM'
      ? 'bg-orange-100 text-orange-800 border-orange-300'
      : 'bg-green-100 text-green-800 border-green-300';

  return (
    <div className="space-y-5">
      <div className="bg-white border border-slate-200 rounded-lg p-5 flex flex-wrap justify-between items-center gap-4">
        <div>
          <div className="text-xs text-slate-500">Explainable Pre-Acquisition Risk Score</div>
          <div className="flex items-center gap-3 mt-1">
            <span className="text-3xl font-bold text-slate-900">{riskData?.overall_risk_score ?? 0} / 100</span>
            {riskData?.risk_category && (
              <span className={`px-3 py-1 rounded-full border text-xs font-bold ${badgeTone}`}>
                {riskData.risk_category} RISK
              </span>
            )}
          </div>
          <p className="text-xs text-slate-600 mt-2 max-w-3xl">{riskData?.explanation}</p>
        </div>

        <button
          onClick={runAnalysis}
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold rounded"
        >
          <RefreshCw className="w-3.5 h-3.5" /> {loading ? 'Evaluating...' : 'Re-Evaluate Risk Factors'}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Contributing Risk Factors */}
        <div className="lg:col-span-7 bg-white border border-slate-200 rounded-lg p-4 space-y-3 text-xs">
          <div className="font-bold text-sm text-slate-900 flex items-center gap-1.5">
            <ShieldAlert className="w-4 h-4 text-red-600" /> Evidence-Backed Risk Factors ({riskData?.factors?.length || 0})
          </div>
          {(riskData?.factors || []).map((f: any, idx: number) => (
            <div key={idx} className="p-3 rounded border border-slate-200 bg-slate-50 space-y-1">
              <div className="flex justify-between items-center">
                <span className="font-bold text-slate-900">{f.factor_name}</span>
                <span className="font-mono font-semibold text-blue-700">+{f.weight_contribution} pts ({f.severity})</span>
              </div>
              <p className="text-slate-600">{f.evidence_detail}</p>
            </div>
          ))}
        </div>

        {/* Verification Steps & Synthetic ML Transparency */}
        <div className="lg:col-span-5 space-y-4 text-xs">
          <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-2.5">
            <div className="font-bold text-sm text-slate-900 flex items-center gap-1.5">
              <CheckSquare className="w-4 h-4 text-green-600" /> Suggested Pre-Acquisition Verification Steps
            </div>
            <ul className="list-disc pl-5 space-y-1.5 text-slate-700">
              {(riskData?.suggested_verification_steps || []).map((step: string, i: number) => (
                <li key={i}>{step}</li>
              ))}
            </ul>
          </div>

          {riskData?.ml_reference && (
            <div className="bg-slate-900 text-slate-100 rounded-lg p-4 space-y-2">
              <div className="font-bold text-xs flex items-center gap-1.5 text-sky-300">
                <Cpu className="w-4 h-4" /> Scikit-learn Synthetic Benchmark Reference
              </div>
              <div>Predicted Class: <strong>{riskData.ml_reference.ml_predicted_category}</strong></div>
              <div className="text-slate-300">Dataset: {riskData.ml_reference.training_data_source}</div>
              <div className="text-slate-300">
                Synthetic Set Fit Accuracy: <strong>{riskData.ml_reference.evaluated_synthetic_accuracy_pct}%</strong>
              </div>
              <p className="text-[11px] text-amber-300 pt-1">{riskData.ml_reference.validation_caveat}</p>
            </div>
          )}
        </div>
      </div>

      {/* Flagged Parcels Table */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
        <div className="p-4 border-b border-slate-200 font-bold text-sm text-slate-900">
          Parcels Requiring Pre-Acquisition Attention
        </div>
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-100 text-slate-700">
            <tr>
              <th className="p-3">Parcel ID</th>
              <th className="p-3">Survey No</th>
              <th className="p-3">Village</th>
              <th className="p-3">Classification</th>
              <th className="p-3">Document Status</th>
              <th className="p-3">Risk Category</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {(riskData?.affected_parcels || []).map((p: any) => (
              <tr key={p.id}>
                <td className="p-3 font-mono font-semibold text-blue-700">{p.parcel_code}</td>
                <td className="p-3">{p.survey_number}</td>
                <td className="p-3">{p.village}</td>
                <td className="p-3">{p.land_classification}</td>
                <td className="p-3">{p.document_status}</td>
                <td className="p-3 font-bold">{p.risk_category}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};