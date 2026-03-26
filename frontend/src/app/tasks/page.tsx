'use client';

import { useState, useEffect } from 'react';
import { useTranslation } from '@/lib/i18n';
import { tasksAPI } from '@/lib/api';
import type { Task } from '@/lib/types';
import SpeakButton from '@/components/SpeakButton';
import ShareSheet from '@/components/ShareSheet';

export default function TasksPage() {
  const { t, locale } = useTranslation();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [filter, setFilter] = useState<'all' | 'active' | 'completed'>('all');
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState<number | null>(null);
  const [form, setForm] = useState({ title: '', description: '', due_at: '', priority: 'medium' as string });
  const [loading, setLoading] = useState(true);
  const [shareText, setShareText] = useState('');

  const load = async () => {
    try {
      const data = await tasksAPI.list();
      setTasks(data);
    } catch { /* ignore */ }
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const filtered = tasks.filter(t =>
    filter === 'all' ? true : t.status === filter
  );

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.title || !form.due_at) return;
    try {
      if (editId) {
        await tasksAPI.update(editId, form);
      } else {
        await tasksAPI.create(form);
      }
      setShowForm(false);
      setEditId(null);
      setForm({ title: '', description: '', due_at: '', priority: 'medium' });
      await load();
    } catch { /* ignore */ }
  };

  const handleComplete = async (id: number) => {
    await tasksAPI.complete(id);
    await load();
  };

  const handleDelete = async (id: number) => {
    if (!confirm(t('tasks.delete_confirm'))) return;
    await tasksAPI.delete(id);
    await load();
  };

  const handleIcal = async (id: number) => {
    try {
      const blob = await tasksAPI.downloadIcal(id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `task-${id}.ics`;
      a.click();
      URL.revokeObjectURL(url);
    } catch { /* ignore */ }
  };

  const startEdit = (task: Task) => {
    setForm({ title: task.title, description: task.description, due_at: task.due_at.slice(0, 16), priority: task.priority });
    setEditId(task.id);
    setShowForm(true);
  };

  const priorityColor = (p: string) => {
    if (p === 'high') return 'bg-red-100 text-red-700';
    if (p === 'low') return 'bg-green-100 text-green-700';
    return 'bg-yellow-100 text-yellow-700';
  };

  return (
    <div className="max-w-4xl mx-auto space-y-4">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('tasks.title')}</h1>
          <p className="text-sm text-gray-500">{t('tasks.subtitle')}</p>
        </div>
        <button onClick={() => { setEditId(null); setForm({ title: '', description: '', due_at: '', priority: 'medium' }); setShowForm(true); }}
          className="px-4 py-2 bg-seva-600 text-white rounded-lg hover:bg-seva-700 text-sm font-medium">
          + {t('tasks.create')}
        </button>
      </div>

      <div className="flex gap-2">
        {(['all', 'active', 'completed'] as const).map(f => (
          <button key={f} onClick={() => setFilter(f)}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium ${filter === f ? 'bg-seva-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}>
            {f === 'all' ? 'All' : t(`tasks.${f}`)}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="text-center py-8 text-gray-400">{t('common.loading')}</div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-12 text-gray-400">{t('tasks.no_tasks')}</div>
      ) : (
        <div className="space-y-3">
          {filtered.map(task => (
            <div key={task.id} className={`bg-white rounded-xl border p-4 ${task.status === 'completed' ? 'opacity-60' : ''}`}>
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${priorityColor(task.priority)}`}>
                      {t(`tasks.priority_${task.priority}`)}
                    </span>
                    {task.status === 'completed' && (
                      <span className="text-xs px-2 py-0.5 rounded-full bg-gray-100 text-gray-500">
                        {t('tasks.completed')}
                      </span>
                    )}
                  </div>
                  <h3 className={`font-semibold text-gray-900 mt-1 ${task.status === 'completed' ? 'line-through' : ''}`}>
                    {task.title}
                  </h3>
                  {task.description && (
                    <p className="text-sm text-gray-500 mt-1 line-clamp-2">{task.description}</p>
                  )}
                  <p className="text-xs text-gray-400 mt-1">
                    {t('tasks.due_at')}: {new Date(task.due_at).toLocaleString()}
                  </p>
                </div>
                <div className="flex items-center gap-1 flex-shrink-0">
                  <SpeakButton text={`${task.title}. ${task.description}`} lang={locale} />
                  <button onClick={() => setShareText(`${task.title}\n${task.description}\nDue: ${task.due_at}`)}
                    className="p-1.5 text-gray-400 hover:text-gray-600" title={t('share.title')}>📤</button>
                  {task.status === 'active' && (
                    <button onClick={() => handleComplete(task.id)}
                      className="p-1.5 text-green-600 hover:bg-green-50 rounded" title={t('tasks.mark_complete')}>✅</button>
                  )}
                  <button onClick={() => handleIcal(task.id)}
                    className="p-1.5 text-blue-500 hover:bg-blue-50 rounded" title={t('tasks.export_ical')}>📅</button>
                  <button onClick={() => startEdit(task)}
                    className="p-1.5 text-gray-400 hover:text-gray-600 rounded" title={t('common.edit')}>✏️</button>
                  <button onClick={() => handleDelete(task.id)}
                    className="p-1.5 text-red-400 hover:text-red-600 rounded" title={t('common.delete')}>🗑️</button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {showForm && (
        <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
          <form onSubmit={handleSubmit} className="bg-white rounded-xl p-6 w-full max-w-md space-y-4">
            <h2 className="text-lg font-semibold">{editId ? t('tasks.edit') : t('tasks.create')}</h2>
            <input type="text" required placeholder={t('tasks.task_title')} value={form.title}
              onChange={e => setForm({ ...form, title: e.target.value })}
              className="w-full border rounded-lg px-3 py-2 text-sm" />
            <textarea placeholder={t('tasks.description')} value={form.description}
              onChange={e => setForm({ ...form, description: e.target.value })}
              className="w-full border rounded-lg px-3 py-2 text-sm" rows={3} />
            <input type="datetime-local" required value={form.due_at}
              onChange={e => setForm({ ...form, due_at: e.target.value })}
              className="w-full border rounded-lg px-3 py-2 text-sm" />
            <div className="flex gap-3">
              {(['low', 'medium', 'high'] as const).map(p => (
                <label key={p} className="flex items-center gap-1.5 text-sm">
                  <input type="radio" name="priority" value={p} checked={form.priority === p}
                    onChange={() => setForm({ ...form, priority: p })} />
                  <span className={`px-2 py-0.5 rounded-full text-xs ${priorityColor(p)}`}>
                    {t(`tasks.priority_${p}`)}
                  </span>
                </label>
              ))}
            </div>
            <div className="flex gap-2 justify-end">
              <button type="button" onClick={() => { setShowForm(false); setEditId(null); }}
                className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-lg">{t('common.cancel')}</button>
              <button type="submit" className="px-4 py-2 bg-seva-600 text-white rounded-lg text-sm font-medium hover:bg-seva-700">
                {t('tasks.save')}
              </button>
            </div>
          </form>
        </div>
      )}

      <ShareSheet isOpen={!!shareText} onClose={() => setShareText('')} text={shareText} title={t('tasks.title')} />
    </div>
  );
}
