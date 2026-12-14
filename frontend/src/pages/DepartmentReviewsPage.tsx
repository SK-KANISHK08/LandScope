import React, { useEffect, useState } from 'react';
import { Building2, Plus, Send, CheckCircle2 } from 'lucide-react';
import api from '../services/api';
import { useProject } from '../context/ProjectContext';
import { useAuth } from '../context/AuthContext';

const REVIEW_STATUSES = [
  'Not Started',
  'Under Review',
  'Clarification Required',
  'Observation Submitted',
  'Approved for Further Review',
];

export const DepartmentReviewsPage: React.FC = () => {
  const { selectedProject } = useProject();
  const { hasRole } = useAuth();
  const canAssign = hasRole(['Administrator', 'Project Planner']);
  const canReview = hasRole(['Administrator', 'Department Reviewer', 'Project Planner']);

  const [allDepts, setAllDepts] = useState<any[]>([]);
  const [reviews, setReviews] = useState<any[]>([]);
  const [selectedReview, setSelectedReview] = useState<any | null>(null);
  const [deptToAdd, setDeptToAdd] = useState<string>('');
  const [statusVal, setStatusVal] = useState('Under Review');
  const [observations, setObservations] = useState('');
  const [recommendations, setRecommendations] = useState('');
  const [commentText, setCommentText] = useState('');
  const [toast, setToast] = useState('');

  const loadData = async () => {
    if (!selectedProject) return;
    const [dRes, rRes] = await Promise.all([
      api.get('/departments'),
      api.get(`/departments/project/${selectedProject.id}/reviews`),
    ]);
    setAllDepts(dRes.data);
    setReviews(rRes.data);
    if (rRes.data.length > 0) {
      const current = selectedReview ? rRes.data.find((x: any) => x.id === selectedReview.id) : null;
      const target = current || rRes.data[0];
      setSelectedReview(target);
      setStatusVal(target.review_status);
      setObservations(target.risk_observations || '');
      setRecommendations(target.recommendations || '');
    } else {
      setSelectedReview(null);
    }
  };

  useEffect(() => {
    loadData();
  }, [selectedProject]);

  const handleAssignDept = async () => {
    if (!selectedProject || !deptToAdd) return;
    await api.post('/departments/reviews', {
      project_id: selectedProject.id,
      department_id: Number(deptToAdd),
    });
    setToast('Department added to project review workflow.');
    loadData();
  };

  const handleSaveReview = async () => {
    if (!selectedReview) return;
    await api.put(`/departments/reviews/${selectedReview.id}`, {
      review_status: statusVal,
      risk_observations: observations,
      recommendations,
    });
    setToast('Department review status and observations saved.');
    loadData();
  };

  const handleAddComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedReview || !commentText.trim()) return;
    await api.post(`/departments/reviews/${selectedReview.id}/comments`, {
      comment_type: statusVal === 'Clarification Required' ? 'Clarification Request' : 'Observation',
      comment_text: commentText.trim(),
    });
    setCommentText('');
    loadData();
  };

  if (!selectedProject) {
    return <div className="p-6 bg-white border rounded-lg text-xs text-slate-600">Select an active project first.</div>;
  }

  const assignedIds = new Set(reviews.map((r) => r.department_id));
  const unassignedDepts = allDepts.filter((d) => !assignedIds.has(d.id));

  return (
    <div className="space-y-5 text-xs">
      <div className="bg-blue-50 border border-blue-200 text-blue-900 p-3 rounded-md flex flex-wrap justify-between items-center gap-3">
        <span>
          <strong>Internal Pre-Acquisition Coordination:</strong> Department review statuses track inter-agency scrutiny and do not represent statutory clearances.
        </span>
        {canAssign && unassignedDepts.length > 0 && (
          <div className="flex items-center gap-2">
            <select
              value={deptToAdd}
              onChange={(e) => setDeptToAdd(e.target.value)}
              className="border border-blue-300 bg-white rounded px-2.5 py-1 text-slate-800"
            >
              <option value="">+ Assign Relevant Department (15 Supported)</option>
              {unassignedDepts.map((d) => (
                <option key={d.id} value={d.id}>{d.name}</option>
              ))}
            </select>
            <button onClick={handleAssignDept} className="inline-flex items-center gap-1 px-3 py-1 bg-blue-600 text-white font-semibold rounded">
              <Plus className="w-3.5 h-3.5" /> Assign
            </button>
          </div>
        )}
      </div>

      {toast && (
        <div className="p-2.5 bg-green-50 border border-green-200 text-green-800 rounded flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" /> <span>{toast}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Assigned Departments List */}
        <div className="lg:col-span-4 bg-white border border-slate-200 rounded-lg p-4 space-y-2">
          <div className="font-bold text-sm text-slate-900 flex items-center gap-1.5 mb-2">
            <Building2 className="w-4 h-4 text-blue-600" /> Assigned Departments ({reviews.length})
          </div>
          {reviews.map((rev) => (
            <button
              key={rev.id}
              onClick={() => {
                setSelectedReview(rev);
                setStatusVal(rev.review_status);
                setObservations(rev.risk_observations || '');
                setRecommendations(rev.recommendations || '');
              }}
              className={`w-full text-left p-3 rounded border transition-colors ${
                selectedReview?.id === rev.id ? 'border-blue-600 bg-blue-50/70' : 'border-slate-200 hover:bg-slate-50'
              }`}
            >
              <div className="font-bold text-slate-900">{rev.department_name}</div>
              <div className="mt-1 flex justify-between items-center">
                <span className="text-[11px] text-slate-500">{rev.department_code}</span>
                <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-800 font-semibold text-[10px]">
                  {rev.review_status}
                </span>
              </div>
            </button>
          ))}
        </div>

        {/* Department Review Workspace */}
        {selectedReview && (
          <div className="lg:col-span-8 bg-white border border-slate-200 rounded-lg p-5 space-y-4">
            <div className="border-b border-slate-200 pb-3">
              <h2 className="text-base font-bold text-slate-900">{selectedReview.department_name}</h2>
              <p className="text-slate-600 mt-1"><strong>Mandate:</strong> {selectedReview.department_purpose}</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 bg-slate-50 p-3.5 rounded border border-slate-200">
              <div>
                <div className="font-bold text-slate-800 mb-1">Department Review Checklist</div>
                <ul className="list-disc pl-4 space-y-1 text-slate-700">
                  {(selectedReview.checklist_template || []).map((item: string, i: number) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              </div>
              <div>
                <div className="font-bold text-slate-800 mb-1">Required Input Packages</div>
                <ul className="list-disc pl-4 space-y-1 text-slate-700">
                  {(selectedReview.required_documents || []).map((doc: string, i: number) => (
                    <li key={i}>{doc}</li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="space-y-3">
              <div>
                <label className="font-bold block mb-1">Internal Review Status</label>
                <select
                  disabled={!canReview}
                  value={statusVal}
                  onChange={(e) => setStatusVal(e.target.value)}
                  className="w-full md:w-72 border border-slate-300 rounded p-2"
                >
                  {REVIEW_STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
              <div>
                <label className="font-bold block mb-1">Department Risk Observations</label>
                <textarea
                  rows={2}
                  disabled={!canReview}
                  value={observations}
                  onChange={(e) => setObservations(e.target.value)}
                  placeholder="Record alignment conflicts, utility crossings, or revenue record issues..."
                  className="w-full border border-slate-300 rounded p-2"
                />
              </div>
              <div>
                <label className="font-bold block mb-1">Departmental Recommendations</label>
                <textarea
                  rows={2}
                  disabled={!canReview}
                  value={recommendations}
                  onChange={(e) => setRecommendations(e.target.value)}
                  placeholder="Enter recommended mitigation or alignment adjustments..."
                  className="w-full border border-slate-300 rounded p-2"
                />
              </div>
              {canReview && (
                <button onClick={handleSaveReview} className="px-4 py-2 bg-blue-600 text-white font-semibold rounded">
                  Save Department Review
                </button>
              )}
            </div>

            {/* Discussion & Clarification Log */}
            <div className="pt-3 border-t border-slate-200 space-y-2.5">
              <div className="font-bold text-slate-900">Inter-Departmental Notes & Clarifications</div>
              {(selectedReview.comments || []).map((c: any) => (
                <div key={c.id} className="p-2.5 bg-slate-50 border border-slate-200 rounded">
                  <div className="font-semibold text-slate-800">{c.author_name} ({c.comment_type})</div>
                  <div className="text-slate-700 mt-0.5">{c.comment_text}</div>
                </div>
              ))}
              <form onSubmit={handleAddComment} className="flex gap-2">
                <input
                  value={commentText}
                  onChange={(e) => setCommentText(e.target.value)}
                  placeholder="Add observation or clarification note..."
                  className="flex-1 border border-slate-300 rounded px-3 py-1.5"
                />
                <button type="submit" className="inline-flex items-center gap-1 px-3 py-1.5 bg-slate-800 text-white rounded font-semibold">
                  <Send className="w-3.5 h-3.5" /> Post
                </button>
              </form>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};