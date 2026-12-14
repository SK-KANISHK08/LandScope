import React, { useEffect, useState } from 'react';
import { Bell, Check } from 'lucide-react';
import api from '../services/api';

export const NotificationsPage: React.FC = () => {
  const [items, setItems] = useState<any[]>([]);

  const load = () => {
    api.get('/notifications').then((res) => setItems(res.data));
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3 text-xs">
      <div className="font-bold text-sm text-slate-900 flex items-center gap-1.5">
        <Bell className="w-4 h-4 text-blue-600" /> System Alerts & Review Notifications
      </div>
      {items.length === 0 && <div className="text-slate-500">No notifications recorded.</div>}
      {items.map((n) => (
        <div
          key={n.id}
          className={`p-3 rounded border flex justify-between items-start gap-3 ${
            n.is_read ? 'bg-slate-50 border-slate-200' : 'bg-blue-50/60 border-blue-200'
          }`}
        >
          <div>
            <div className="font-bold text-slate-900">{n.title}</div>
            <div className="text-slate-700 mt-0.5">{n.message}</div>
            <div className="text-[11px] text-slate-400 mt-1">{n.created_at}</div>
          </div>
          {!n.is_read && (
            <button
              onClick={async () => {
                await api.put(`/notifications/${n.id}/read`);
                load();
              }}
              className="inline-flex items-center gap-1 px-2.5 py-1 bg-white border border-slate-300 rounded text-slate-700"
            >
              <Check className="w-3 h-3" /> Mark Read
            </button>
          )}
        </div>
      ))}
    </div>
  );
};