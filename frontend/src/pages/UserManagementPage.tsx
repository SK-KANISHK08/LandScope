import React, { useEffect, useState } from 'react';
import api from '../services/api';
import type { User, RoleName } from '../types';
import { useAuth } from '../context/AuthContext';

const ROLES: RoleName[] = [
  'Administrator',
  'Project Planner',
  'Land Records Officer',
  'GIS Officer',
  'Department Reviewer',
];

export const UserManagementPage: React.FC = () => {
  const { hasRole } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [error, setError] = useState('');

  const loadUsers = () => {
    api
      .get<User[]>('/auth/users')
      .then((res) => setUsers(res.data))
      .catch((err) => setError(err?.response?.data?.detail || 'Administrator access required.'));
  };

  useEffect(() => {
    if (hasRole(['Administrator'])) {
      loadUsers();
    } else {
      setError('Access Denied: Only Administrators can view or modify user roles.');
    }
  }, [hasRole]);

  const handleRoleChange = async (userId: number, role_name: string, is_active: boolean) => {
    await api.put(`/auth/users/${userId}/role`, { role_name, is_active });
    loadUsers();
  };

  if (error) {
    return <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-md text-xs">{error}</div>;
  }

  return (
    <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
      <div className="p-4 border-b border-slate-200">
        <h2 className="text-sm font-bold text-slate-900">Authorized Personnel & Role Assignments</h2>
      </div>
      <table className="w-full text-left text-xs">
        <thead className="bg-slate-100 text-slate-700">
          <tr>
            <th className="p-3">Officer Name</th>
            <th className="p-3">Email</th>
            <th className="p-3">Department</th>
            <th className="p-3">Assigned Role</th>
            <th className="p-3">Status</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-200">
          {users.map((u) => (
            <tr key={u.id}>
              <td className="p-3 font-medium text-slate-900">{u.full_name}</td>
              <td className="p-3 text-slate-600">{u.email}</td>
              <td className="p-3 text-slate-600">{u.department_name || '—'}</td>
              <td className="p-3">
                <select
                  value={u.role_name}
                  onChange={(e) => handleRoleChange(u.id, e.target.value, u.is_active)}
                  className="border border-slate-300 rounded px-2 py-1 text-xs"
                >
                  {ROLES.map((r) => (
                    <option key={r} value={r}>{r}</option>
                  ))}
                </select>
              </td>
              <td className="p-3">
                <span className={`px-2 py-0.5 rounded text-[11px] font-medium ${u.is_active ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700'}`}>
                  {u.is_active ? 'Active' : 'Inactive'}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};