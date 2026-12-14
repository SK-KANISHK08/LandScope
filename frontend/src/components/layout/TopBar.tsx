import React, { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Search, Bell, LogOut, ShieldCheck, ChevronRight } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useProject } from '../../context/ProjectContext';

const PAGE_TITLES: Record<string, string> = {
  '/dashboard': 'Executive Intelligence Dashboard',
  '/projects': 'Infrastructure Project Registry',
  '/documents': 'AI Document Investigation & Verification',
  '/land-intelligence': 'Land Record Relationship Intelligence',
  '/gis-map': 'Interactive Spatial & Cadastral GIS Map',
  '/route-simulator': 'Corridor Routing & Scenario Simulation',
  '/risk-intelligence': 'Explainable Land Acquisition Risk Engine',
  '/social-impact': 'Social & Livelihood Impact Assessment',
  '/environmental': 'Environmental & Ecological Overlay Analysis',
  '/department-reviews': 'Multi-Department Review Workflow (15 Depts)',
  '/recommendations': 'Decision-Support Recommendations',
  '/reports': 'Official PDF Decision-Support Reports',
  '/notifications': 'System Alerts & Notifications',
  '/users': 'Role & User Access Management',
  '/settings': 'System Configuration & Environment Status',
};

export const TopBar: React.FC = () => {
  const { user, logout } = useAuth();
  const { projects, selectedProject, setSelectedProject } = useProject();
  const location = useLocation();
  const navigate = useNavigate();
  const [globalQuery, setGlobalQuery] = useState('');

  const pageTitle = PAGE_TITLES[location.pathname] || 'LANDSCOPE AI Workspace';

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (globalQuery.trim()) {
      navigate(`/projects?search=${encodeURIComponent(globalQuery.trim())}`);
    }
  };

  return (
    <header className="bg-white border-b border-slate-200 px-6 py-3 flex flex-wrap items-center justify-between gap-4">
      <div>
        <div className="flex items-center gap-1.5 text-xs text-slate-500">
          <span>LANDSCOPE AI</span>
          <ChevronRight className="w-3.5 h-3.5" />
          <span className="text-blue-700 font-medium">{pageTitle}</span>
        </div>
        <h1 className="text-base font-bold text-slate-900 mt-0.5">{pageTitle}</h1>
      </div>

      <div className="flex items-center gap-3 flex-wrap">
        {/* Active Project Selector */}
        <div className="flex items-center gap-2 bg-slate-50 border border-slate-300 rounded-md px-2.5 py-1.5">
          <span className="text-xs font-semibold text-slate-600">Active Project:</span>
          <select
            value={selectedProject?.id || ''}
            onChange={(e) => {
              const found = projects.find((p) => p.id === Number(e.target.value)) || null;
              setSelectedProject(found);
            }}
            className="text-xs font-medium text-slate-900 bg-transparent focus:outline-none max-w-[230px]"
          >
            {projects.length === 0 && <option value="">No projects registered</option>}
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.project_code} — {p.name}
              </option>
            ))}
          </select>
        </div>

        {/* Global Search */}
        <form onSubmit={handleSearch} className="relative hidden md:block">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
          <input
            type="text"
            value={globalQuery}
            onChange={(e) => setGlobalQuery(e.target.value)}
            placeholder="Search project code or name..."
            className="pl-8 pr-3 py-1.5 text-xs border border-slate-300 rounded-md bg-slate-50 focus:bg-white focus:border-blue-600 focus:outline-none w-52"
          />
        </form>

        <button
          onClick={() => navigate('/notifications')}
          className="p-2 text-slate-600 hover:bg-slate-100 rounded-md relative"
          title="Notifications"
        >
          <Bell className="w-4 h-4" />
        </button>

        {/* User Profile & Role Badge */}
        <div className="flex items-center gap-2.5 pl-3 border-l border-slate-200">
          <div className="text-right">
            <div className="text-xs font-semibold text-slate-900">{user?.full_name}</div>
            <div className="inline-flex items-center gap-1 text-[11px] font-medium text-blue-700 bg-blue-50 px-1.5 py-0.5 rounded">
              <ShieldCheck className="w-3 h-3" />
              {user?.role_name}
            </div>
          </div>
          <button
            onClick={logout}
            className="p-2 text-slate-500 hover:text-red-600 hover:bg-red-50 rounded-md"
            title="Sign Out"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
};