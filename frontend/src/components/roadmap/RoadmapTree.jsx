import {
  CheckCircle2,
  Clock,
  BookOpen,
  FolderGit2,
  Layers,
  ChevronRight
} from 'lucide-react';
import Badge from '../ui/Badge';

export default function RoadmapTree({ modules = [], onSelectModule }) {

  return (
    <div className="relative pl-6 md:pl-8 space-y-6 before:absolute before:left-3 md:before:left-4 before:top-4 before:bottom-4 before:w-0.5 before:bg-[var(--border-medium)]">
      {modules.map((mod, index) => {
        const status = String(mod.status || 'AVAILABLE').toUpperCase();
        const isCompleted = status === 'COMPLETED' || status === 'MASTERED';
        const isInProgress = status === 'LEARNING' || status === 'IN_PROGRESS';

        return (
          <div key={mod.id} className="relative group">
            {/* Timeline Marker Node */}
            <div
              className={`absolute -left-6 md:-left-8 top-5 w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold transition-all ${isCompleted
                  ? 'bg-emerald-500 text-white shadow-md shadow-emerald-500/30'
                  : isInProgress
                    ? 'bg-blue-600 text-white ring-4 ring-blue-500/20 shadow-md shadow-blue-500/30'
                    : 'bg-[var(--bg-surface-elevated)] text-[var(--text-muted)] border border-[var(--border-strong)]'
                }`}
            >
              {isCompleted ? <CheckCircle2 size={14} /> : mod.number || index + 1}
            </div>

            {/* Module Card */}
            <div
              onClick={() => onSelectModule?.(mod)}
              className={`p-5 rounded-2xl border transition-all cursor-pointer ${isInProgress
                  ? 'bg-gradient-to-r from-[var(--bg-surface)] to-[var(--bg-surface-elevated)] border-blue-500/30 shadow-lg shadow-blue-500/5'
                  : 'bg-[var(--bg-surface)] border-[var(--border-subtle)] hover:border-[var(--border-medium)] hover:translate-x-1'
                }`}
            >
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-2">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono font-bold text-blue-400">
                    MODULE {mod.number || `0${index + 1}`}
                  </span>
                  <Badge
                    variant={
                      mod.difficulty === 'Expert'
                        ? 'rose'
                        : mod.difficulty === 'Advanced'
                          ? 'purple'
                          : 'blue'
                    }
                    size="xs"
                  >
                    {mod.difficulty || 'Advanced'}
                  </Badge>
                  {isInProgress && (
                    <Badge variant="amber" size="xs">
                      In progress
                    </Badge>
                  )}
                  {isCompleted && (
                    <Badge variant="emerald" size="xs">
                      Mastered ({mod.masteryLevel || 95}%)
                    </Badge>
                  )}
                </div>

                <div className="flex items-center gap-3 text-xs text-[var(--text-muted)]">
                  <span className="flex items-center gap-1">
                    <Clock size={12} /> {Math.max(1, Math.round((mod.estimated_minutes || 60) / 60))}h estimated
                  </span>
                  <span className="flex items-center gap-1">
                    <BookOpen size={12} /> {(mod.topics || mod.learning_objectives || []).length || 'Planned'} lessons
                  </span>
                </div>
              </div>

              <h4 className="text-base font-bold text-[var(--text-primary)] group-hover:text-blue-400 transition-colors">
                {mod.title}
              </h4>
              <p className="text-xs text-[var(--text-secondary)] mt-1.5 line-clamp-2 leading-relaxed">
                {mod.description}
              </p>

              {/* In-progress progress bar */}
              {isInProgress && (
                <div className="mt-4 pt-3 border-t border-[var(--border-subtle)]">
                  <div className="flex items-center justify-between text-[11px] mb-1.5">
                    <span className="text-[var(--text-muted)]">Current mastery velocity</span>
                    <span className="font-bold text-blue-400">{Math.round(mod.mastery_score || 0)}% mastery</span>
                  </div>
                  <div className="w-full bg-[var(--bg-base)] h-1.5 rounded-full overflow-hidden">
                    <div
                      className="bg-gradient-to-r from-blue-500 to-indigo-500 h-full rounded-full"
                      style={{ width: `${Math.max(0, Math.min(100, mod.mastery_score || 0))}%` }}
                    ></div>
                  </div>
                </div>
              )}

              {/* Card Footer Actions */}
              <div className="mt-4 pt-3 border-t border-[var(--border-subtle)] flex items-center justify-between text-xs">
                <div className="flex items-center gap-3 text-[11px] text-[var(--text-muted)]">
                  <span className="flex items-center gap-1">
                    <Layers size={12} /> Resources added when the course is built
                  </span>
                  <span className="flex items-center gap-1">
                    <FolderGit2 size={12} /> {mod.learning_objectives?.length || 0} objectives
                  </span>
                </div>

                <span className="text-xs font-semibold text-blue-400 flex items-center gap-1 group-hover:translate-x-1 transition-transform">
                  {isInProgress ? 'Resume Lesson' : isCompleted ? 'Review Concepts' : 'Explore Syllabus'}
                  <ChevronRight size={14} />
                </span>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
