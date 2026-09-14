import { useQuery } from '@tanstack/react-query';
import { GitBranch, Lock, Route } from 'lucide-react';
import * as api from '../../api';

export default function KnowledgeGraph({ onSelectConcept }) {
  const roadmaps = useQuery({ queryKey: ['roadmaps'], queryFn: () => api.getRoadmaps().then(response => response.data) });
  if (roadmaps.isLoading) return <div className="reference-card p-8">Loading your dependency graph…</div>;
  if (roadmaps.isError) return <div className="reference-card p-8">Unable to load learning paths.</div>;
  const modules = roadmaps.data.flatMap(roadmap => roadmap.modules.map(module => ({ ...module, roadmap })));
  if (!modules.length) return <div className="reference-card p-8 text-center"><GitBranch className="mx-auto"/><h2 className="text-xl font-semibold mt-3">Your graph will appear here</h2><p className="text-sm text-[var(--text-secondary)] mt-2">Create a roadmap to see its real module dependencies.</p></div>;
  return <section className="reference-card p-6"><div className="flex gap-2 items-center"><Route size={18}/><h2 className="text-lg font-semibold">Module dependency map</h2></div><p className="text-sm text-[var(--text-secondary)] mt-2">Dependencies come directly from your saved roadmap.</p><div className="mt-5 grid md:grid-cols-2 gap-3">{modules.map(module => <button onClick={() => onSelectConcept?.(module)} className="text-left rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-4 hover:bg-[var(--bg-surface-hover)]" key={module.id}><b className="block">{module.title}</b><span className="text-xs text-[var(--text-muted)]">{module.roadmap.title}</span><div className="flex flex-wrap gap-1 mt-3">{module.prerequisites?.length ? module.prerequisites.map(item => <span className="text-xs rounded bg-[var(--bg-surface)] px-2 py-1" key={item}>{item}</span>) : <span className="text-xs flex gap-1 text-[var(--text-muted)]"><Lock size={12}/> No prerequisite modules</span>}</div></button>)}</div></section>;
}
