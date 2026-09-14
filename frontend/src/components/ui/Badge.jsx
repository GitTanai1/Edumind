export default function Badge({ children, variant = 'default', size = 'sm' }) {
  const styles = {
    default: 'bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)] border-[var(--border-subtle)]',
    blue: 'bg-blue-500/10 text-blue-400 border-blue-500/25',
    emerald: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/25',
    amber: 'bg-amber-500/10 text-amber-400 border-amber-500/25',
    purple: 'bg-purple-500/10 text-purple-400 border-purple-500/25',
    rose: 'bg-rose-500/10 text-rose-400 border-rose-500/25',
  };

  const sizes = {
    xs: 'text-[10px] px-1.5 py-0.5',
    sm: 'text-xs px-2.5 py-0.5',
    md: 'text-xs px-3 py-1'
  };

  return (
    <span
      className={`inline-flex items-center gap-1 font-medium rounded-full border ${styles[variant] || styles.default} ${sizes[size]}`}
    >
      {children}
    </span>
  );
}
