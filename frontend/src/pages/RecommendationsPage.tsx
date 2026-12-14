import React, { useEffect, useState } from 'react';
import { Lightbulb, RefreshCw, CheckCircle, AlertTriangle, HelpCircle, ArrowRight } from 'lucide-react';
import api from '../services/api';
import { useProject } from '../context/ProjectContext';

export const RecommendationsPage: React.FC = () => {
  const { selectedProject } = useProject();
  const [rec, setRec] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const loadRecommendation = () => {
    if (!selectedProject) return;
    setLoading(true);
    api
      .post(`/recommendations/generate/${selectedProject.id}`)
      .then((res) => setRec(res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadRecommendation();
  }, [selectedProject]);

  if (!selectedProject) {
    return <div className="p-6 bg-white border rounded-lg text-xs text-slate-600">Select an active project first.</div>;
  }

  return (
    <div className="space-y-5 text-xs">
      <div className="bg-white border border-slate-200 rounded-lg p-5 space-y-3">
        <div className="flex flex-wrap justify-between items-center gap-3">
          <div className="flex items-center gap-2">
            <Lightbulb className="w-5 h-5 text-blue-600" />
            <h2 className="text-base font-bold text-slate-900">
              Evidence-Based Decision Recommendation
              {rec?.recommended_scenario_code && (
                <span className="ml-2 px-2.5 py-0.5 rounded bg-blue-600 text-white text-xs">
                  Preferred Option: {rec.recommended_scenario_code}
                </span>
              )}
            </h2>
          </div>
          <button
            onClick={loadRecommendation}
            disabled={loading}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 bg-slate-900 text-white font-semibold rounded"
          >
            <RefreshCw className="w-3.5 h-3.5" /> {loading ? 'Synthesizing...' : 'Refresh Recommendation'}
          </button>
        </div>

        <p className="text-sm text-slate-800 leading-relaxed bg-blue-50/70 border border-blue-200 p-4 rounded-md">
          {rec?.executive_summary}
        </p>
        <div className="text-[11px] text-slate-500">{rec?.disclaimer}</div>
      </div>

      {/* Supporting Evidence */}
      <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-2">
        <div className="font-bold text-sm text-slate-900">Verified Quantitative & Record Evidence</div>
        <ul className="list-disc pl-5 space-y-1 text-slate-700">
          {(rec?.supporting_evidence || []).map((item: string, i: number) => <li key={i}>{item}</li>)}
        </ul>
      </div>

      {/* Pros, Cons, Risks & Missing Info */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-white border border-green-200 rounded-lg p-4 space-y-2">
          <div className="font-bold text-green-800 flex items-center gap-1.5">
            <CheckCircle className="w-4 h-4" /> Advantages
          </div>
          <ul className="list-disc pl-5 space-y-1 text-slate-700">
            {(rec?.advantages || []).map((a: string, i: number) => <li key={i}>{a}</li>)}
          </ul>
        </div>

        <div className="bg-white border border-orange-200 rounded-lg p-4 space-y-2">
          <div className="font-bold text-orange-800 flex items-center gap-1.5">
            <AlertTriangle className="w-4 h-4" /> Disadvantages & Trade-offs
          </div>
          <ul className="list-disc pl-5 space-y-1 text-slate-700">
            {(rec?.disadvantages || []).map((d: string, i: number) => <li key={i}>{d}</li>)}
          </ul>
        </div>

        <div className="bg-white border border-red-200 rounded-lg p-4 space-y-2">
          <div className="font-bold text-red-800 flex items-center gap-1.5">
            <AlertTriangle className="w-4 h-4" /> Unresolved Risks Requiring Mitigation
          </div>
          <ul className="list-disc pl-5 space-y-1 text-slate-700">
            {(rec?.unresolved_risks || []).map((r: string, i: number) => <li key={i}>{r}</li>)}
          </ul>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-2">
          <div className="font-bold text-slate-800 flex items-center gap-1.5">
            <HelpCircle className="w-4 h-4 text-blue-600" /> Missing Information & Pending Verifications
          </div>
          <ul className="list-disc pl-5 space-y-1 text-slate-700">
            {(rec?.missing_information || []).map((m: string, i: number) => <li key={i}>{m}</li>)}
          </ul>
        </div>
      </div>

      {/* Suggested Next Steps */}
      <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-2">
        <div className="font-bold text-sm text-slate-900 flex items-center gap-1.5">
          <ArrowRight className="w-4 h-4 text-blue-600" /> Suggested Next Administrative & Field Steps
        </div>
        <ol className="list-decimal pl-5 space-y-1.5 text-slate-700">
          {(rec?.suggested_next_steps || []).map((s: string, i: number) => <li key={i}>{s}</li>)}
        </ol>
      </div>
    </div>
  );
};