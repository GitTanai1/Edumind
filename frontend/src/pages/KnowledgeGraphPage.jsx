import { useNavigate } from 'react-router-dom';
import KnowledgeGraph from '../components/roadmap/KnowledgeGraph';

export default function KnowledgeGraphPage() {
  const navigate = useNavigate();

  return (
    <div className="space-y-8 animate-in fade-in duration-300">
      {/* Header */}
      <div className="pb-4 border-b border-[var(--border-subtle)]">
        <div className="flex items-center gap-2 mb-1">
          <span className="text-xs font-mono font-bold text-blue-400 uppercase tracking-wider">
            Semantic Concept Topography
          </span>
          <span className="w-1.5 h-1.5 rounded-full bg-blue-400"></span>
        </div>
        <h1 className="h1-title text-[var(--text-primary)]">
          Knowledge & Dependency Graph
        </h1>
        <p className="text-xs sm:text-sm text-[var(--text-secondary)] mt-0.5">
          A multi-dimensional visualization of foundational systems concepts, prerequisites, and live mastery states.
        </p>
      </div>

      {/* Interactive Graph Component */}
      <KnowledgeGraph
        onSelectConcept={() => navigate('/roadmaps')}
      />
    </div>
  );
}
