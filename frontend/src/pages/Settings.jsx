import { Bell, Palette, Target } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { getPreferences, updatePreferences } from '../api';

const Toggle = ({ checked, onChange, label, description }) => <label className="settings-toggle"><span><b>{label}</b><small>{description}</small></span><input type="checkbox" checked={checked} onChange={event => onChange(event.target.checked)}/><i aria-hidden="true"/></label>;
export default function Settings() {
  const client = useQueryClient();
  const preferencesQuery = useQuery({ queryKey: ['preferences'], queryFn: async () => (await getPreferences()).data });
  const save = useMutation({
    mutationFn: updatePreferences,
    onSuccess: response => client.setQueryData(['preferences'], response.data)
  });
  const preferences = preferencesQuery.data || { daily_goal_minutes: 30, reminders_enabled: true, preferred_difficulty: 'beginner', preferred_resource_type: 'balanced' };
  const update = changes => save.mutate({ ...preferences, ...changes });
  return <div className="max-w-3xl space-y-6"><header><p className="eyebrow">Preferences</p><h1 className="h1-title">Settings</h1><p className="text-sm text-[var(--text-secondary)] mt-2">Small preferences that help EduMind fit your routine.</p></header>{preferencesQuery.isError && <p className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">We could not load your account preferences. Check that the backend is running and you are signed in.</p>}<section className="reference-card p-6"><div className="flex gap-3"><Target size={19} className="text-[var(--accent-brand)]"/><div><h2 className="text-lg font-semibold">Learning preferences</h2><p className="text-xs text-[var(--text-muted)] mt-1">Set a modest, sustainable daily target.</p></div></div><label className="settings-field">Daily study target<select disabled={preferencesQuery.isLoading || save.isPending} value={preferences.daily_goal_minutes} onChange={event => update({ daily_goal_minutes: Number(event.target.value) })}><option value="15">15 minutes</option><option value="30">30 minutes</option><option value="45">45 minutes</option><option value="60">1 hour</option><option value="90">90 minutes</option><option value="120">2 hours</option></select></label></section><section className="reference-card p-6"><div className="flex gap-3 mb-4"><Bell size={19} className="text-[var(--accent-brand)]"/><div><h2 className="text-lg font-semibold">Notifications</h2><p className="text-xs text-[var(--text-muted)] mt-1">Saved securely to your EduMind account.</p></div></div><Toggle checked={preferences.reminders_enabled} onChange={reminders_enabled => update({ reminders_enabled })} label="Learning reminders" description="A gentle prompt to return to your plan."/></section><section id="appearance" className="reference-card p-6"><div className="flex gap-3"><Palette size={19} className="text-[var(--accent-brand)]"/><div><h2 className="text-lg font-semibold">Appearance</h2><p className="text-sm text-[var(--text-secondary)] mt-1">EduMind uses a calm, high-contrast warm theme designed for long study sessions.</p></div></div></section></div>;
}
