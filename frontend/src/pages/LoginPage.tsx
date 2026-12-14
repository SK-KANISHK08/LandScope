import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Landmark, Lock, Mail, AlertCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const DEMO_ACCOUNTS = [
  { role: 'Administrator', email: 'admin@landscope.gov.in' },
  { role: 'Project Planner', email: 'planner@landscope.gov.in' },
  { role: 'Land Records Officer', email: 'records@landscope.gov.in' },
  { role: 'GIS Officer', email: 'gis@landscope.gov.in' },
  { role: 'Department Reviewer', email: 'reviewer@landscope.gov.in' },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('admin@landscope.gov.in');
  const [password, setPassword] = useState('Admin@123');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await login(email, password);
      navigate('/dashboard');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Authentication failed. Check credentials.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-100 flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-white rounded-xl shadow-md border border-slate-200 overflow-hidden">
        <div className="bg-[#0f2342] text-white px-6 py-5 flex items-center gap-3">
          <div className="p-2.5 bg-blue-600 rounded-lg">
            <Landmark className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-wide">LANDSCOPE AI</h1>
            <p className="text-xs text-slate-300">
              Pre-Acquisition Land Intelligence & Corridor Impact Platform
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {error && (
            <div className="p-3 rounded-md bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Official Email ID</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-md focus:border-blue-600 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-md focus:border-blue-600 focus:outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2.5 bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold rounded-md transition-colors disabled:opacity-50"
          >
            {submitting ? 'Authenticating...' : 'Sign In to Government Workspace'}
          </button>

          <div className="pt-3 border-t border-slate-200">
            <div className="text-[11px] font-semibold text-slate-500 uppercase mb-2">
              Demonstration Role Accounts (Password: Admin@123)
            </div>
            <div className="grid grid-cols-1 gap-1.5">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  type="button"
                  key={acc.email}
                  onClick={() => {
                    setEmail(acc.email);
                    setPassword('Admin@123');
                  }}
                  className="flex justify-between items-center text-left px-2.5 py-1.5 text-xs bg-slate-50 hover:bg-blue-50 border border-slate-200 rounded"
                >
                  <span className="font-medium text-slate-800">{acc.role}</span>
                  <span className="text-slate-500 font-mono text-[11px]">{acc.email}</span>
                </button>
              ))}
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};