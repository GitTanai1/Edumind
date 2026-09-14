import { BookOpen, Clock, LockKeyhole, Target, X } from 'lucide-react';

export default function ModuleSyllabusPanel({ module, onClose, onBuildCourse, isBuilding = false }) {
  if (!module) return null;
  const objectives = module.learning_objectives || [];
  const topics = module.topics || [];
  const prerequisites = module.prerequisites || [];
  return <section className="module-syllabus-panel" aria-label={`${module.title} syllabus`}>
    <div className="module-syllabus-head"><div><p className="eyebrow">Module syllabus</p><h3>{module.title}</h3></div><button className="icon-button" onClick={onClose} aria-label="Close module syllabus"><X size={18}/></button></div>
    <p className="module-syllabus-description">{module.description || 'This module is part of your saved learning path.'}</p>
    <div className="module-syllabus-meta"><span><Clock size={14}/>{Math.max(1, Math.round((module.estimated_minutes || 60) / 60))} hours estimated</span><span><BookOpen size={14}/>{topics.length || objectives.length || 'Planned'} learning topics</span></div>
    {!!objectives.length && <div className="module-syllabus-section"><h4><Target size={15}/>Learning objectives</h4><ul>{objectives.map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}</ul></div>}
    {!!topics.length && <div className="module-syllabus-section"><h4><BookOpen size={15}/>Topics</h4><ul>{topics.map((item, index) => <li key={`${item}-${index}`}>{typeof item === 'string' ? item : item?.title || String(item)}</li>)}</ul></div>}
    {!!prerequisites.length && <div className="module-syllabus-section"><h4><LockKeyhole size={15}/>Prerequisites</h4><p>{prerequisites.map(item => typeof item === 'string' ? item : item?.title).filter(Boolean).join(', ')}</p></div>}
    <div className="module-syllabus-actions"><button className="btn-pill-secondary text-xs" onClick={onClose}>Back to roadmap</button><button className="btn-pill-primary text-xs" onClick={onBuildCourse} disabled={isBuilding}>{isBuilding ? 'Building course...' : 'Build this roadmap into a course'}</button></div>
  </section>;
}
