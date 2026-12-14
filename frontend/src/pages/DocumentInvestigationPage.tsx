import React, { useEffect, useState } from 'react';
import { Upload, FileCheck2, AlertTriangle, RefreshCw, Download, ShieldCheck } from 'lucide-react';
import api from '../services/api';
import { useProject } from '../context/ProjectContext';
import { useAuth } from '../context/AuthContext';

const DOC_CATEGORIES = [
  'Patta', 'Chitta', 'Adangal', 'Survey records',
  'Sale deeds', 'Land ownership-related documents',
  'Land classification records', 'Other supporting records',
];

export const DocumentInvestigationPage: React.FC = () => {
  const { selectedProject } = useProject();
  const { hasRole } = useAuth();
  const canVerify = hasRole(['Administrator', 'Land Records Officer']);
  const canUpload = hasRole(['Administrator', 'Land Records Officer', 'Project Planner']);

  const [documents, setDocuments] = useState<any[]>([]);
  const [selectedDoc, setSelectedDoc] = useState<any | null>(null);
  const [category, setCategory] = useState('Patta');
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const [editFields, setEditFields] = useState<any>({});
  const [verifyStatus, setVerifyStatus] = useState('Verified');
  const [officerComments, setOfficerComments] = useState('');

  const loadDocuments = () => {
    if (!selectedProject) return;
    api.get(`/documents?project_id=${selectedProject.id}`).then((res) => {
      setDocuments(res.data);
      if (res.data.length > 0) {
        const current = selectedDoc ? res.data.find((d: any) => d.id === selectedDoc.id) : null;
        const target = current || res.data[0];
        setSelectedDoc(target);
        setEditFields(target.extracted_fields || {});
        setVerifyStatus(target.verification_status === 'Discrepancy Flagged' ? 'Verified' : target.verification_status);
      } else {
        setSelectedDoc(null);
      }
    });
  };

  useEffect(() => {
    loadDocuments();
  }, [selectedProject]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProject || !file) return;
    setUploading(true);
    setErrorMsg('');
    setStatusMsg('');
    const formData = new FormData();
    formData.append('project_id', String(selectedProject.id));
    formData.append('document_category', category);
    formData.append('file', file);
    try {
      const res = await api.post('/documents/upload', formData);
      setStatusMsg(`Uploaded & analysed '${res.data.file_name}' (OCR Confidence: ${res.data.ocr_confidence}%).`);
      setFile(null);
      loadDocuments();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || 'Document upload failed.');
    } finally {
      setUploading(false);
    }
  };

  const handleSaveFields = async () => {
    if (!selectedDoc) return;
    await api.put(`/documents/${selectedDoc.id}/fields`, editFields);
    setStatusMsg('Corrected revenue fields saved to database.');
    loadDocuments();
  };

  const handleVerifySubmit = async () => {
    if (!selectedDoc) return;
    await api.post(`/documents/${selectedDoc.id}/verify`, {
      status: verifyStatus,
      officer_comments: officerComments,
    });
    setStatusMsg(`Document status updated to '${verifyStatus}'.`);
    setOfficerComments('');
    loadDocuments();
  };

  if (!selectedProject) {
    return <div className="p-6 bg-white border rounded-lg text-xs text-slate-600">Select an active project from the top bar first.</div>;
  }

  return (
    <div className="space-y-5">
      <div className="bg-amber-50 border border-amber-200 text-amber-900 px-4 py-2.5 rounded-md text-xs">
        <strong>Advisory Notice:</strong> OCR output is not legally verified information. A Land Records Officer must inspect and verify extracted fields before pre-acquisition reliance.
      </div>

      {statusMsg && <div className="p-3 bg-green-50 border border-green-200 text-green-800 text-xs rounded">{statusMsg}</div>}
      {errorMsg && <div className="p-3 bg-red-50 border border-red-200 text-red-800 text-xs rounded">{errorMsg}</div>}

      {/* Upload Bar */}
      {canUpload && (
        <form onSubmit={handleUpload} className="bg-white p-4 rounded-lg border border-slate-200 flex flex-wrap items-end gap-4 text-xs">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Document Category</label>
            <select value={category} onChange={(e) => setCategory(e.target.value)} className="border border-slate-300 rounded px-3 py-2">
              {DOC_CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div className="flex-1 min-w-[220px]">
            <label className="block font-semibold text-slate-700 mb-1">Select Land Record (PDF, JPG, JPEG, PNG)</label>
            <input
              type="file"
              accept=".pdf,.jpg,.jpeg,.png"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="w-full border border-slate-300 rounded px-2.5 py-1.5"
            />
          </div>
          <button
            type="submit"
            disabled={!file || uploading}
            className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded disabled:opacity-50"
          >
            <Upload className="w-4 h-4" />
            {uploading ? 'Running OCR & Extraction...' : 'Upload & Investigate'}
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Document Queue */}
        <div className="lg:col-span-4 bg-white border border-slate-200 rounded-lg p-4 space-y-2">
          <h2 className="text-sm font-bold text-slate-900 mb-2">Project Land Records ({documents.length})</h2>
          {documents.length === 0 && <div className="text-xs text-slate-500">No documents uploaded for this project yet.</div>}
          {documents.map((doc) => (
            <button
              key={doc.id}
              onClick={() => {
                setSelectedDoc(doc);
                setEditFields(doc.extracted_fields || {});
              }}
              className={`w-full text-left p-3 rounded border text-xs transition-colors ${
                selectedDoc?.id === doc.id ? 'border-blue-600 bg-blue-50/60' : 'border-slate-200 hover:bg-slate-50'
              }`}
            >
              <div className="flex justify-between items-start gap-2">
                <span className="font-semibold text-slate-900 truncate">{doc.file_name}</span>
                <span
                  className={`px-2 py-0.5 rounded text-[10px] font-semibold shrink-0 ${
                    doc.verification_status === 'Verified'
                      ? 'bg-green-100 text-green-800'
                      : doc.verification_status === 'Discrepancy Flagged'
                      ? 'bg-red-100 text-red-800'
                      : 'bg-orange-100 text-orange-800'
                  }`}
                >
                  {doc.verification_status}
                </span>
              </div>
              <div className="text-slate-500 mt-1">
                {doc.document_category} • OCR Confidence: <strong>{doc.ocr_confidence}%</strong>
              </div>
            </button>
          ))}
        </div>

        {/* Investigation & Officer Verification Workspace */}
        {selectedDoc && (
          <div className="lg:col-span-8 bg-white border border-slate-200 rounded-lg p-5 space-y-5 text-xs">
            <div className="flex flex-wrap justify-between items-center gap-2 border-b border-slate-200 pb-3">
              <div>
                <h3 className="text-sm font-bold text-slate-900">{selectedDoc.file_name}</h3>
                <p className="text-slate-500">Category: {selectedDoc.document_category} • OCR Confidence: {selectedDoc.ocr_confidence}%</p>
              </div>
              <div className="flex gap-2">
                {canVerify && (
                  <button
                    onClick={async () => {
                      await api.post(`/documents/${selectedDoc.id}/analyse`);
                      loadDocuments();
                    }}
                    className="inline-flex items-center gap-1 px-3 py-1.5 border border-slate-300 rounded hover:bg-slate-50"
                  >
                    <RefreshCw className="w-3.5 h-3.5" /> Re-run OCR
                  </button>
                )}
                <a
                  href={`${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'}/documents/${selectedDoc.id}/download`}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 px-3 py-1.5 border border-slate-300 rounded hover:bg-slate-50"
                >
                  <Download className="w-3.5 h-3.5" /> Download
                </a>
              </div>
            </div>

            {/* Detected Inconsistencies */}
            {selectedDoc.inconsistencies?.length > 0 && (
              <div className="space-y-2">
                <div className="font-bold text-red-700 flex items-center gap-1.5">
                  <AlertTriangle className="w-4 h-4" /> Detected Record Inconsistencies ({selectedDoc.inconsistencies.length})
                </div>
                {selectedDoc.inconsistencies.map((iss: any) => (
                  <div key={iss.id} className="p-2.5 rounded bg-red-50 border border-red-200 text-red-900">
                    <span className="font-bold">[{iss.severity}] {iss.issue_type}:</span> {iss.description}
                  </div>
                ))}
              </div>
            )}

            {/* Editable Extracted Revenue Fields */}
            <div>
              <div className="font-bold text-slate-800 mb-2">Extracted Revenue Fields (Review & Correct Before Verification)</div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                {[
                  ['document_number', 'Document Number'],
                  ['survey_number', 'Survey Number'],
                  ['subdivision_number', 'Subdivision Number'],
                  ['recorded_owner_name', 'Recorded Owner Name'],
                  ['village', 'Village'],
                  ['taluk', 'Taluk'],
                  ['district', 'District'],
                  ['land_extent', 'Land Extent'],
                  ['land_classification', 'Land Classification'],
                  ['registration_date', 'Registration Date'],
                  ['issuing_authority', 'Issuing Authority'],
                ].map(([key, label]) => (
                  <div key={key}>
                    <label className="block text-[11px] font-semibold text-slate-600 mb-0.5">{label}</label>
                    <input
                      disabled={!canVerify}
                      value={editFields[key] || ''}
                      onChange={(e) => setEditFields({ ...editFields, [key]: e.target.value })}
                      className="w-full border border-slate-300 rounded p-1.5"
                    />
                  </div>
                ))}
              </div>
              {canVerify && (
                <div className="mt-3 flex justify-end">
                  <button onClick={handleSaveFields} className="px-3.5 py-1.5 bg-slate-800 text-white rounded font-semibold">
                    Save Corrected Fields
                  </button>
                </div>
              )}
            </div>

            {/* Raw OCR Text */}
            <div>
              <div className="font-bold text-slate-800 mb-1">Raw Extracted / OCR Text</div>
              <pre className="p-3 bg-slate-50 border border-slate-200 rounded max-h-32 overflow-y-auto whitespace-pre-wrap font-mono text-[11px]">
                {selectedDoc.raw_extracted_text}
              </pre>
            </div>

            {/* Human Officer Verification Sign-off */}
            {canVerify && (
              <div className="p-4 bg-slate-50 border border-slate-200 rounded-lg space-y-3">
                <div className="font-bold text-slate-900 flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-blue-600" /> Land Records Officer Verification Decision
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <div>
                    <label className="block font-semibold mb-1">Verification Status</label>
                    <select
                      value={verifyStatus}
                      onChange={(e) => setVerifyStatus(e.target.value)}
                      className="w-full border border-slate-300 rounded p-2 bg-white"
                    >
                      <option value="Verified">Verified</option>
                      <option value="Discrepancy Flagged">Discrepancy Flagged</option>
                      <option value="Awaiting Verification">Awaiting Verification</option>
                      <option value="Unreadable">Unreadable</option>
                    </select>
                  </div>
                  <div className="md:col-span-2">
                    <label className="block font-semibold mb-1">Officer Remarks / Field Notes</label>
                    <input
                      placeholder="Enter verification notes or mismatch resolution details..."
                      value={officerComments}
                      onChange={(e) => setOfficerComments(e.target.value)}
                      className="w-full border border-slate-300 rounded p-2 bg-white"
                    />
                  </div>
                </div>
                <button
                  onClick={handleVerifySubmit}
                  className="inline-flex items-center gap-1.5 px-4 py-2 bg-green-600 hover:bg-green-700 text-white font-semibold rounded"
                >
                  <FileCheck2 className="w-4 h-4" /> Submit Verification Record
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};