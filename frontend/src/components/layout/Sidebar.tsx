import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard, FolderKanban, FileSearch, Network, Map, Route,
  ShieldAlert, Users, Trees, Building2, Lightbulb, FileSpreadsheet,
  Bell, UserCog, Settings, Landmark
} from 'lucide-react';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/projects', label: 'Projects', icon: FolderKanban },
  { to: '/documents', label: 'Document Investigation', icon: FileSearch },
  { to: '/land-intelligence', label: 'Land Intelligence', icon: Network },
  { to: '/gis-map', label: 'GIS Map', icon: Map },
  { to: '/route-simulator', label: 'Route Simulator', icon: Route },
  { to: '/risk-intelligence', label: 'Risk Intelligence', icon: ShieldAlert },
  { to: '/social-impact', label: 'Social Impact', icon: Users },
  { to: '/environmental', label: 'Environmental Analysis', icon: Trees },
  { to: '/department-reviews', label: 'Department Reviews', icon: Building2 },
  { to: '/recommendations', label: 'Recommendations', icon: Lightbulb },
  { to: '/reports', label: 'Reports', icon: FileSpreadsheet },
  { to: '/notifications', label: 'Notifications', icon: Bell },
  { to: '/users', label: 'User Management', icon: UserCog },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const Sidebar: React.FC = () => {
  return (
    <aside className="w-64 bg-[#0f2342] text-slate-100 flex flex-col shrink-0 min-h-screen border-r border-slate-800">
      <div className="px-5 py-4 border-b border-slate-800 flex items-center gap-3">
        <div className="p-2 bg-blue-600 rounded-lg">
          <Landmark className="w-5 h-5 text-white" />
        </div>
        <div>
          <div className="font-bold tracking-wide text-sm text-white">LANDSCOPE AI</div>
          <div className="text-[11px] text-slate-300">Land & Corridor Intelligence</div>
        </div>
      </div>

      <nav className="flex-1 px-3 py-3 space-y-0.5 overflow-y-auto">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-md text-xs font-medium transition-colors ${
                isActive
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
              }`
            }
          >
            <Icon className="w-4 h-4 shrink-0" />
            <span className="truncate">{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="p-3 border-t border-slate-800 text-[11px] text-slate-400">
        Decision-Support System Only • Not a Legal Registry
      </div>
    </aside>
  );
};