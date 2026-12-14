import React, { useEffect, useState } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend
} from 'recharts';
import { AlertTriangle, CheckCircle2, Clock, FileText, FolderKanban, MapPin, ShieldAlert } from 'lucide-react';
import api from '../services/api';
import type { DashboardSummary } from '../types';

const RISK_COLORS: Record<string, string> = {
  HIGH: '#dc2626',
  MEDIUM: '#ea580c',
  LOW: '#16a34a',
};

export const DashboardPage: React.FC = () => {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get('/dashboard/summary'), api.get('/dashboard/analytics')])
      .then(([sumRes, anaRes]) => {
        setSummary(sumRes.data);
        setAnalytics(anaRes.data);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-sm text-slate-500 py-10 text-center">Loading intelligence metrics from database...</div>;
  }

  const kpis = summary?.kpis;

  const kpiCards = [
    { label: 'Total Projects', value: kpis?.total_projects ?? 0, icon: FolderKanban, tone: 'text-blue-700 bg-blue-50' },
    { label: 'Projects Under Analysis', value: kpis?.projects_under_analysis ?? 0, icon: Clock, tone: 'text-indigo-700 bg-indigo-50' },
    { label: 'Total Parcels Analysed', value: kpis?.total_parcels_analysed ?? 0, icon: MapPin, tone: 'text-slate-700 bg-slate-100' },
    { label: 'Documents Uploaded', value: kpis?.documents_uploaded ?? 0, icon: FileText, tone: 'text-blue-700 bg-blue-50' },
    { label: 'Awaiting Verification', value: kpis?.documents_awaiting_verification ?? 0, icon: AlertTriangle, tone: 'text-orange-700 bg-orange-50' },
    { label: 'High-Risk Parcels', value: kpis?.high_risk_parcels ?? 0, icon: ShieldAlert, tone: 'text-red-700 bg-red-50' },
    { label: 'Medium-Risk Parcels', value: kpis?.medium_risk_parcels ?? 0, icon: AlertTriangle, tone: 'text-orange-700 bg-orange-50' },
    { label: 'Low-Risk Parcels', value: kpis?.low_risk_parcels ?? 0, icon: CheckCircle2, tone: 'text-green-700 bg-green-50' },
    { label: 'Affected Land Area (ha)', value: kpis?.estimated_affected_land_area_ha ?? 0, icon: MapPin, tone: 'text-slate-800 bg-slate-100' },
    { label: 'Pending Dept Reviews', value: kpis?.pending_department_reviews ?? 0, icon: Clock, tone: 'text-orange-700 bg-orange-50' },
    { label: 'Environmental Alerts', value: kpis?.environmental_alerts ?? 0, icon: AlertTriangle, tone: 'text-red-700 bg-red-50' },
  ];

  return (
    <div className="space-y-6">
      <div className="bg-blue-50 border border-blue-200 text-blue-900 px-4 py-2.5 rounded-md text-xs flex justify-between items-center">
        <span>{summary?.data_note}</span>
        <span className="font-semibold">Decision-Support Advisory Mode</span>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-6 gap-3">
        {kpiCards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="bg-white border border-slate-200 rounded-lg p-3.5 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-medium text-slate-500">{card.label}</span>
                <span className={`p-1.5 rounded ${card.tone}`}>
                  <Icon className="w-3.5 h-3.5" />
                </span>
              </div>
              <div className="text-xl font-bold text-slate-900 mt-2">{card.value}</div>
            </div>
          );
        })}
      </div>

      {/* 4 Required Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <h2 className="text-sm font-bold text-slate-800 mb-3">Project Status Distribution</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.project_status_chart || []}>
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <h2 className="text-sm font-bold text-slate-800 mb-3">Parcel Risk Distribution</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={analytics?.risk_distribution_chart || []} dataKey="count" nameKey="name" outerRadius={80} label>
                  {(analytics?.risk_distribution_chart || []).map((entry: any) => (
                    <Cell key={entry.name} fill={RISK_COLORS[entry.name] || '#64748b'} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <h2 className="text-sm font-bold text-slate-800 mb-3">Document Verification Status</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.document_verification_chart || []}>
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0f2342" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <h2 className="text-sm font-bold text-slate-800 mb-3">Project Land Area Impact Comparison (ha)</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.project_impact_chart || []}>
                <XAxis dataKey="project" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="required_area_ha" name="Required Land (ha)" fill="#0284c7" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Activity, Notifications & Pending Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <h3 className="text-sm font-bold text-slate-800 mb-3">Recent Audit Activity</h3>
          <div className="space-y-2.5 text-xs">
            {(analytics?.recent_activity || []).map((item: any) => (
              <div key={item.id} className="border-b border-slate-100 pb-2">
                <div className="font-semibold text-slate-800">{item.action}</div>
                <div className="text-slate-500 truncate">{item.details || item.entity_type}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <h3 className="text-sm font-bold text-slate-800 mb-3">System Notifications</h3>
          <div className="space-y-2.5 text-xs">
            {(analytics?.notifications || []).map((n: any) => (
              <div key={n.id} className="p-2.5 rounded bg-slate-50 border border-slate-200">
                <div className="font-semibold text-slate-900">{n.title}</div>
                <div className="text-slate-600 mt-0.5">{n.message}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <h3 className="text-sm font-bold text-slate-800 mb-3">Pending Verification Actions</h3>
          <div className="space-y-2.5 text-xs">
            {(analytics?.pending_actions || []).length === 0 ? (
              <div className="text-slate-500">All uploaded documents verified.</div>
            ) : (
              (analytics?.pending_actions || []).map((act: any, i: number) => (
                <div key={i} className="flex justify-between items-center p-2 bg-orange-50 border border-orange-200 rounded">
                  <span className="font-medium text-slate-800 truncate pr-2">{act.title}</span>
                  <span className="text-[11px] font-semibold text-orange-800 shrink-0">{act.status}</span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};