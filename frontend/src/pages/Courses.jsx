import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Clock,
  Play,
  Plus
} from 'lucide-react';
import * as api from '../api';
import Badge from '../components/ui/Badge';

export default function Courses() {
  const navigate = useNavigate();
  const { data: courses, isLoading } = useQuery({
    queryKey: ['courses'],
    queryFn: () => api.getCourses().then((r) => r.data)
  });

  return (
    <div className="space-y-8 animate-in fade-in duration-300">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-[var(--border-subtle)]">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-mono font-bold text-blue-400 uppercase tracking-wider">
              Enrolled Curricula
            </span>
            <span className="w-1.5 h-1.5 rounded-full bg-blue-400"></span>
          </div>
          <h1 className="h1-title text-[var(--text-primary)]">My Courses & Curricula</h1>
          <p className="text-xs sm:text-sm text-[var(--text-secondary)] mt-0.5">
            Active courses synthesized from your specific career milestones and engineering goals.
          </p>
        </div>

        <button
          onClick={() => navigate('/learn')}
          className="btn-pill-brand text-xs flex items-center gap-2"
        >
          <Plus size={15} />
          <span>Synthesize New Course</span>
        </button>
      </div>

      {/* Courses Grid */}
      {isLoading && <div className="reference-card p-6">Loading courses…</div>}
      {!isLoading && !courses?.length && <div className="reference-card p-8 text-center text-[var(--text-secondary)]">No courses yet. Build one from a roadmap or a YouTube playlist.</div>}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {courses?.map((course) => {
          const progress = course.progress_percent ?? 0;

          return (
            <div
              key={course.id}
              className="reference-card flex flex-col justify-between p-6 hover:border-blue-500/40 transition-all group"
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <Badge variant="blue" size="xs">
                    {course.level}
                  </Badge>
                  <span className="text-xs font-mono text-[var(--text-muted)] flex items-center gap-1">
                    <Clock size={12} /> {course.estimated_hours}h
                  </span>
                </div>

                <h3 className="text-lg font-bold text-[var(--text-primary)] group-hover:text-blue-400 transition-colors line-clamp-2">
                  {course.title}
                </h3>
                <p className="text-xs text-[var(--text-secondary)] mt-2 line-clamp-3 leading-relaxed">
                  {course.description}
                </p>
              </div>

              <div className="mt-6 pt-4 border-t border-[var(--border-subtle)] space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-[var(--text-muted)]">Progress</span>
                  <span className="font-bold text-blue-400">{progress}% complete</span>
                </div>
                <div className="w-full bg-[var(--bg-base)] h-1.5 rounded-full overflow-hidden">
                  <div
                    className="bg-gradient-to-r from-blue-500 to-emerald-400 h-full rounded-full"
                    style={{ width: `${progress}%` }}
                  ></div>
                </div>

                <button
                  onClick={() => navigate(`/courses/${course.id}`)}
                  className="w-full mt-2 btn-pill-primary text-xs py-2 flex items-center justify-center gap-2"
                >
                  <Play size={13} className="fill-current" />
                  <span>Resume Course</span>
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
