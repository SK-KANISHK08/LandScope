import React, { useEffect, useState } from 'react';
import { Server, Shield, Database, CheckCircle2, AlertTriangle } from 'lucide-react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';

export const SettingsPage: React.FC = () => {
  const { user } = useAuth();
  const [health, setHealth] = useState<any>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get('/health')
      .then((res) => setHealth(res.data))
      .catch(() => setError('Unable to reach backend /api/health endpoint.'));
  }, []);

  return (
    <div className="space-y-5 text-xs">
      <div className="bg-white border border-slate-200 rounded-lg p-5 space-y-4">
        <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
          <Server className="w-5 h-5 text-blue-600" />
          <div>
            <h2 className="text-sm font-bold text-slate-900">LANDSCOPE AI System & Service Diagnostics</h2>
            <p className="text-slate-500">Live runtime status of backend API, spatial storage layer, and security controls</p>
          </div>
        </div>

        {error ? (
          <div className="p-3 bg-red-50 border border-red-200 text-red-700 rounded flex items-center gap-2">
            <AlertTriangle className="w-4 h-4" /> <span>{error}</span>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-3.5 bg-slate-50 border border-slate-200 rounded">
              <div className="text-slate-500 font-semibold">API Service Status</div>
              <div className="mt-1 font-bold text-green-700 flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4" /> {health?.status?.toUpperCase() || 'CHECKING...'}
              </div>
            </div>
            <div className="p-3.5 bg-slate-50 border border-slate-200 rounded">
              <div className="text-slate-500 font-semibold">Spatial Database Backend</div>
              <div className="mt-1 font-bold text-slate-900 flex items-center gap-1.5">
                <Database className="w-4 h-4 text-blue-600" /> {health?.database_backend || 'Loading...'}
              </div>
            </div>
            <div className="p-3.5 bg-slate-50 border border-slate-200 rounded">
              <div className="text-slate-500 font-semibold">Authenticated Session Role</div>
              <div className="mt-1 font-bold text-blue-700 flex items-center gap-1.5">
                <Shield className="w-4 h-4" /> {user?.role_name} ({user?.email})
              </div>
            </div>
          </div>
        )}

        <div className="p-3.5 bg-blue-50 border border-blue-200 text-blue-900 rounded">
          <strong>Governance & Statutory Boundary:</strong> {health?.disclaimer || 'Decision-support platform only.'}
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg p-5 space-y-2">
        <h3 className="text-sm font-bold text-slate-900">Active Security & Data Integrity Controls</h3>
        <ul className="list-disc pl-5 space-y-1.5 text-slate-700">
          <li><strong>Password & Token Security:</strong> Bcrypt password hashing with signed HS256 JWT Bearer authentication.</li>
          <li><strong>Server-Side RBAC:</strong> Endpoint-level role enforcement across Administrator, Project Planner, Land Records Officer, GIS Officer, and Department Reviewer.</li>
          <li><strong>Upload Validation:</strong> Extension allowlist (PDF, JPG, JPEG, PNG), maximum file size cap, and authenticated file retrieval.</li>
          <li><strong>Audit Trail:</strong> All logins, project mutations, document verifications, route simulations, and PDF exports are recorded in <code>audit_logs</code>.</li>
          <li><strong>Spatial Migration Readiness:</strong> Geometry processing is isolated in <code>app/gis/spatial_engine.py</code> for seamless transition between local SQLite+Shapely and PostgreSQL/PostGIS.</li>
        </ul>
      </div>
    </div>
  );
};