import { BrainCircuit, LoaderCircle, Sparkles } from 'lucide-react';

export default function AIGeneratorModal({ isOpen, goal, mode = 'roadmap' }) {
  if (!isOpen) return null;
  const title = mode === 'youtube' ? 'Building course from YouTube' : 'Designing your learning path';
  const detail = mode === 'youtube'
    ? 'Reading verified video metadata and creating your saved course.'
    : 'EduMind is generating and validating your roadmap. This can take a moment.';
  return <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/55 backdrop-blur-sm" role="status" aria-live="polite">
    <div className="w-full max-w-lg bg-[var(--bg-surface)] border border-[var(--border-strong)] rounded-2xl p-7 shadow-2xl space-y-5">
      <div className="flex items-center gap-3"><div className="w-10 h-10 rounded-xl bg-[var(--accent-brand)] text-white flex items-center justify-center"><Sparkles size={19}/></div><div><h3 className="text-base font-bold text-[var(--text-primary)]">{title}</h3><p className="text-xs text-[var(--text-secondary)] truncate max-w-sm">{goal}</p></div></div>
      <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-4 flex gap-3"><LoaderCircle className="animate-spin text-[var(--accent-brand)] shrink-0" size={19}/><div><b className="text-sm">Working with real learning data</b><p className="text-xs text-[var(--text-secondary)] mt-1 leading-relaxed">{detail}</p></div></div>
      <div className="flex items-center gap-2 text-xs text-[var(--text-muted)]"><BrainCircuit size={15}/><span>Progress appears when the saved course is ready.</span></div>
    </div>
  </div>;
}
