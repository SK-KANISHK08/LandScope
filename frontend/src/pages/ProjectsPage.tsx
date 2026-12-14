import React, { useState } from 'react';
import { Plus, Search, Trash2, Edit2, CheckCircle2 } from 'lucide-react';
import api from '../services/api';
import { useProject } from '../context/ProjectContext';
import { useAuth } from '../context/AuthContext';
import type { Project } from '../types';

const CATEGORIES = [
  'National highways', 'State highways', 'Railway corridors', 'Airports',
  'Industrial corridors', 'Public infrastructure', 'Hospitals', 'Educational institutions',
  'Other government development projects',
];

export const ProjectsPage: React.FC = () => {
  const { projects, refreshProjects, setSelectedProject } = useProject();
  const { hasRole } = useAuth();
  const canEdit = hasRole(['Administrator', 'Project Planner']);

  const [searchTerm, setSearchTerm] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const [form, setForm] = useState({
    name: '',
    category: 'National highways',
    description: '',
    responsible_department: 'Highways Department',
    infrastructure_type: '4-Lane Highway Corridor',
    corridor_width_m: 45,
    estimated_length_km: 25,
    required_land_area_ha: 90,
    priority: 'High',
    estimated_budget_cr: 320,
    start_date: '2026-07-01',
    expected_completion_date: '2028-06-30',
    status: 'Under Analysis',
    start_location_name: '',
    destination_location_name: '',
    start_lat: 13.0827,
    start_lng: 80.2707,
    dest_lat: 13.3665,
    dest_lng: 80.1456,
  });

  const filtered = projects.filter((p) => {
    const matchesSearch =
      !searchTerm ||
      p.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      p.project_code.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesCat = !categoryFilter || p.category === categoryFilter;
    return matchesSearch && matchesCat;
  });

  const handleOpenCreate = () => {
    setEditingId(null);
    setShowForm(true);
    setError('');
  };

  const handleEdit = (p: Project) => {
    setEditingId(p.id);
    setForm({
      name: p.name,
      category: p.category,
      description: p.description || '',
      responsible_department: p.responsible_department,
      infrastructure_type: p.infrastructure_type,
      corridor_width_m: p.corridor_width_m,
      estimated_length_km: p.estimated_length_km,
      required_land_area_ha: p.required_land_area_ha,
      priority: p.priority,
      estimated_budget_cr: p.estimated_budget_cr,
      start_date: p.start_date || '',
      expected_completion_date: p.expected_completion_date || '',
      status: p.status,
      start_location_name: p.location?.start_location_name || '',
      destination_location_name: p.location?.destination_location_name || '',
      start_lat: p.location?.start_lat ?? 13.0827,
      start_lng: p.location?.start_lng ?? 80.2707,
      dest_lat: p.location?.dest_lat ?? 13.3665,
      dest_lng: p.location?.dest_lng ?? 80.1456,
    });
    setShowForm(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    const payload = {
      name: form.name,
      category: form.category,
      description: form.description,
      responsible_department: form.responsible_department,
      infrastructure_type: form.infrastructure_type,
      corridor_width_m: Number(form.corridor_width_m),
      estimated_length_km: Number(form.estimated_length_km),
      required_land_area_ha: Number(form.required_land_area_ha),
      priority: form.priority,
      estimated_budget_cr: Number(form.estimated_budget_cr),
      start_date: form.start_date,
      expected_completion_date: form.expected_completion_date,
      status: form.status,
      location: {
        start_location_name: form.start_location_name,
        destination_location_name: form.destination_location_name,
        start_lat: Number(form.start_lat),
        start_lng: Number(form.start_lng),
        dest_lat: Number(form.dest_lat),
        dest_lng: Number(form.dest_lng),
      },
    };
    try {
      if (editingId) {
        await api.put(`/projects/${editingId}`, payload);
        setMessage('Project updated and persisted to database.');
      } else {
        const res = await api.post('/projects', payload);
        setSelectedProject(res.data);
        setMessage('New infrastructure project registered successfully.');
      }
      setShowForm(false);
      await refreshProjects();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to save project.');
    }
  };

  const handleDelete = async (p: Project) => {
    if (!window.confirm(`Confirm permanent deletion of ${p.project_code} (${p.name})?`)) return;
    await api.delete(`/projects/${p.id}`);
    setMessage(`Project ${p.project_code} deleted.`);
    await refreshProjects();
  };

  return (
    <div className="space-y-5">
      {message && (
        <div className="p-3 rounded-md bg-green-50 border border-green-200 text-green-800 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" />
          <span>{message}</span>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 bg-white p-4 rounded-lg border border-slate-200">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search by code or name..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-9 pr-3 py-1.5 text-xs border border-slate-300 rounded-md w-60"
            />
          </div>
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="text-xs border border-slate-300 rounded-md px-3 py-1.5"
          >
            <option value="">All Categories</option>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>

        {canEdit && (
          <button
            onClick={handleOpenCreate}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold rounded-md"
          >
            <Plus className="w-4 h-4" />
            Register Infrastructure Project
          </button>
        )}
      </div>

      {showForm && (
        <form onSubmit={handleSave} className="bg-white p-5 rounded-lg border border-blue-300 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-slate-900">
            {editingId ? 'Edit Infrastructure Project' : 'Register New Infrastructure Project'}
          </h2>
          {error && <div className="text-xs text-red-600">{error}</div>}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            <div>
              <label className="font-semibold block mb-1">Project Name *</label>
              <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full border border-slate-300 rounded p-2" />
            </div>
            <div>
              <label className="font-semibold block mb-1">Project Category *</label>
              <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="w-full border border-slate-300 rounded p-2">
                {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="font-semibold block mb-1">Responsible Department *</label>
              <input required value={form.responsible_department} onChange={(e) => setForm({ ...form, responsible_department: e.target.value })} className="w-full border border-slate-300 rounded p-2" />
            </div>
            <div>
              <label className="font-semibold block mb-1">Starting Location *</label>
              <input required placeholder="e.g. Chennai, Tamil Nadu, India" value={form.start_location_name} onChange={(e) => setForm({ ...form, start_location_name: e.target.value })} className="w-full border border-slate-300 rounded p-2" />
            </div>
            <div>
              <label className="font-semibold block mb-1">Start Latitude *</label>
              <input type="number" step="any" required value={form.start_lat} onChange={(e) => setForm({ ...form, start_lat: Number(e.target.value) })} className="w-full border border-slate-300 rounded p-2" />
            </div>
            <div>
              <label className="font-semibold block mb-1">Start Longitude *</label>
              <input type="number" step="any" required value={form.start_lng} onChange={(e) => setForm({ ...form, start_lng: Number(e.target.value) })} className="w-full border border-slate-300 rounded p-2" />
            </div>
            <div>
              <label className="font-semibold block mb-1">Destination Location *</label>
              <input required placeholder="e.g. Kanchipuram, Tamil Nadu, India" value={form.destination_location_name} onChange={(e) => setForm({ ...form, destination_location_name: e.target.value })} className="w-full border border-slate-300 rounded p-2" />
            </div>
            <div>
              <label className="font-semibold block mb-1">Destination Latitude *</label>
              <input type="number" step="any" required value={form.dest_lat} onChange={(e) => setForm({ ...form, dest_lat: Number(e.target.value) })} className="w-full border border-slate-300 rounded p-2" />
            </div>
            <div>
              <label className="font-semibold block mb-1">Destination Longitude *</label>
              <input type="number" step="any" required value={form.dest_lng} onChange={(e) => setForm({ ...form, dest_lng: Number(e.target.value) })} className="w-full border border-slate-300 rounded p-2" />
            </div>
            <div>
              <label className="font-semibold block mb-1">Corridor Width (m)</label>
              <input type="number" step="any" value={form.corridor_width_m} onChange={(e) => setForm({ ...form, corridor_width_m: Number(e.target.value) })} className="w-full border border-slate-300 rounded p-2" />
            </div>
            <div>
              <label className="font-semibold block mb-1">Required Land Area (ha)</label>
              <input type="number" step="any" value={form.required_land_area_ha} onChange={(e) => setForm({ ...form, required_land_area_ha: Number(e.target.value) })} className="w-full border border-slate-300 rounded p-2" />
            </div>
            <div>
              <label className="font-semibold block mb-1">Estimated Budget (₹ Cr)</label>
              <input type="number" step="any" value={form.estimated_budget_cr} onChange={(e) => setForm({ ...form, estimated_budget_cr: Number(e.target.value) })} className="w-full border border-slate-300 rounded p-2" />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setShowForm(false)} className="px-3 py-1.5 text-xs border border-slate-300 rounded">Cancel</button>
            <button type="submit" className="px-4 py-1.5 text-xs bg-blue-600 text-white font-semibold rounded">Save Project</button>
          </div>
        </form>
      )}

      {/* Projects Table */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
        <table className="w-full text-left border-collapse text-xs">
          <thead className="bg-slate-100 text-slate-700 border-b border-slate-200">
            <tr>
              <th className="p-3">Project ID</th>
              <th className="p-3">Project Name</th>
              <th className="p-3">Category</th>
              <th className="p-3">Corridor Endpoints</th>
              <th className="p-3">Area (ha)</th>
              <th className="p-3">Status</th>
              <th className="p-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {filtered.map((p) => (
              <tr key={p.id} className="hover:bg-slate-50">
                <td className="p-3 font-mono font-semibold text-blue-700">{p.project_code}</td>
                <td className="p-3 font-medium text-slate-900">
                  {p.name}
                  {p.is_demo_data && (
                    <span className="ml-2 px-1.5 py-0.5 text-[10px] bg-amber-100 text-amber-800 rounded font-semibold">DEMO DATA</span>
                  )}
                </td>
                <td className="p-3 text-slate-600">{p.category}</td>
                <td className="p-3 text-slate-600">
                  {p.location ? `${p.location.start_location_name} → ${p.location.destination_location_name}` : '—'}
                </td>
                <td className="p-3 font-medium">{p.required_land_area_ha} ha</td>
                <td className="p-3">
                  <span className="px-2 py-0.5 rounded-full text-[11px] bg-blue-50 text-blue-700 font-medium">{p.status}</span>
                </td>
                <td className="p-3 text-right space-x-2">
                  <button onClick={() => setSelectedProject(p)} className="text-blue-600 hover:underline font-medium">Select</button>
                  {canEdit && (
                    <>
                      <button onClick={() => handleEdit(p)} className="text-slate-600 hover:text-slate-900"><Edit2 className="w-3.5 h-3.5 inline" /></button>
                      <button onClick={() => handleDelete(p)} className="text-red-600 hover:text-red-800"><Trash2 className="w-3.5 h-3.5 inline" /></button>
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};