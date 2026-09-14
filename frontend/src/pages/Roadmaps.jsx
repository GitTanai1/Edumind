import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { GitBranch, Play, Plus } from 'lucide-react';
import * as api from '../api';
import Badge from '../components/ui/Badge';
import RoadmapGraph from '../components/roadmap/RoadmapGraph';
import RoadmapTree from '../components/roadmap/RoadmapTree';
import ModuleSyllabusPanel from '../components/roadmap/ModuleSyllabusPanel';

export default function Roadmaps() {
  const navigate = useNavigate();
  const client = useQueryClient();
  const query = useQuery({ queryKey: ['roadmaps'], queryFn: () => api.getRoadmaps().then(response => response.data) });
  const [selectedId, setSelectedId] = useState(null);
  const [selectedModule, setSelectedModule] = useState(null);
  const selected = query.data?.find(item => item.id === selectedId) || query.data?.[0] || null;
  const generate = useMutation({ mutationFn: id => api.generateCourse(id), onSuccess: response => { client.invalidateQueries({ queryKey: ['courses'] }); navigate(`/courses/${response.data.id}`); } });

  if (query.isLoading) return <div className="reference-card p-8">Loading your roadmaps...</div>;
  if (query.isError) return <div className="reference-card p-8"><h1 className="h1-title">Roadmaps unavailable</h1><p className="text-sm text-[var(--text-secondary)] mt-2">Please check your backend connection and try again.</p><button className="btn-pill-primary mt-4" onClick={() => query.refetch()}>Try again</button></div>;
  if (!query.data?.length) return <div className="reference-card p-8 text-center"><GitBranch className="mx-auto text-[var(--accent-brand)]"/><h1 className="h1-title mt-4">No roadmaps yet</h1><p className="text-sm text-[var(--text-secondary)] mt-2">Create your first learning path and it will appear here.</p><button className="btn-pill-primary mt-5" onClick={() => navigate('/learn')}>Create a roadmap</button></div>;

  return <div className="space-y-7">
    <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-[var(--border-subtle)]"><div><p className="eyebrow">Learning paths</p><h1 className="h1-title">Roadmaps & skill trees</h1><p className="text-sm text-[var(--text-secondary)] mt-2">Your saved prerequisite-aware learning paths.</p></div><button onClick={() => navigate('/learn')} className="btn-pill-brand flex gap-2 items-center"><Plus size={16}/> New roadmap</button></header>
    <div className="flex gap-2 overflow-x-auto pb-1">{query.data.map(item => <button key={item.id} onClick={() => { setSelectedId(item.id); setSelectedModule(null); }} className={`px-4 py-2 rounded-xl text-sm whitespace-nowrap border ${item.id === selectedId ? 'bg-[var(--accent-brand)] text-white border-[var(--accent-brand)]' : 'bg-[var(--bg-surface)] border-[var(--border-subtle)]'}`}>{item.title}</button>)}</div>
    {selected && <>
      <section className="reference-card p-6 flex flex-col sm:flex-row justify-between gap-5"><div><div className="flex gap-2 items-center"><Badge variant="blue" size="sm">{selected.level}</Badge><span className="text-xs text-[var(--text-muted)]">{selected.estimated_hours} hours · {selected.modules.length} modules</span></div><h2 className="text-2xl font-bold mt-2">{selected.title}</h2><p className="text-sm text-[var(--text-secondary)] mt-1">{selected.objective}</p></div><button onClick={() => generate.mutate(selected.id)} disabled={generate.isPending} className="btn-pill-primary flex items-center gap-2 self-start"><Play size={15}/>{generate.isPending ? 'Building course...' : 'Build course'}</button></section>
      <RoadmapGraph modules={selected.modules} onSelectModule={setSelectedModule}/>
      <RoadmapTree modules={selected.modules} onSelectModule={setSelectedModule}/>
      <ModuleSyllabusPanel module={selectedModule} onClose={() => setSelectedModule(null)} onBuildCourse={() => generate.mutate(selected.id)} isBuilding={generate.isPending}/>
    </>}
  </div>;
}
