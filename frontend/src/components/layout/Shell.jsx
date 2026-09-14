import { useEffect, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { ChevronLeft, ChevronRight, Menu, X } from 'lucide-react';
import { useAuth } from '@clerk/clerk-react';
import * as api from '../../api';
import AccountMenu from './AccountMenu';

const navigation = [['Home', '/dashboard', '/icons/career-growth.png'], ['Learn anything', '/learn', '/icons/artificial-intelligence.png'], ['My courses', '/courses', '/icons/lesson.png'], ['Roadmaps', '/roadmaps', '/icons/department.png'], ['Practice', '/practice', '/icons/binary.png'], ['Study planner', '/planner', '/icons/address-book.png'], ['Progress', '/analytics', '/icons/chart-histogram.png'], ['My library', '/library', '/icons/add-document.png'], ['My profile', '/profile', '/icons/users-alt.png']];

function SidebarNav({ collapsed, onNavigate }) {
  const location = useLocation();
  return <nav className="space-y-1">{navigation.map(([label, to, icon]) => { const active = location.pathname.startsWith(to); return <NavLink key={to} to={to} onClick={onNavigate} className={`sidebar-link ${active ? 'sidebar-link-active' : ''}`} title={collapsed ? label : undefined}><img src={icon} className="sidebar-feature-icon" aria-hidden="true"/><span className={collapsed ? 'sr-only' : ''}>{label}</span></NavLink>; })}</nav>;
}

export default function Shell({ children }) {
  const { getToken } = useAuth(); const [collapsed, setCollapsed] = useState(false); const [mobileOpen, setMobileOpen] = useState(false);
  useEffect(() => { api.setTokenGetter(getToken); }, [getToken]);
  return <div className="min-h-screen bg-[var(--bg-base)] text-[var(--text-primary)]">
    <button aria-label="Open navigation" onClick={() => setMobileOpen(true)} className="mobile-nav-fab md:hidden"><Menu size={19}/></button>
    <aside className={`warm-sidebar hidden md:flex ${collapsed ? 'w-[76px]' : 'w-[248px]'}`}><div className="flex items-center justify-between mb-8"><div className="flex items-center gap-3 overflow-hidden"><div className="brand-mark">e</div>{!collapsed && <div><b className="block tracking-tight">EduMind</b><span className="sidebar-kicker">learning, considered</span></div>}</div><button className="icon-button" aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} onClick={() => setCollapsed(value => !value)}>{collapsed ? <ChevronRight size={16}/> : <ChevronLeft size={16}/>}</button></div><p className={`sidebar-section ${collapsed ? 'sr-only' : ''}`}>Your workspace</p><SidebarNav collapsed={collapsed}/><div className="sidebar-footer"><div className="study-note"><span className="study-note-dot"/><span className={collapsed ? 'sr-only' : ''}>A gentle pace is still progress.</span></div><AccountMenu collapsed={collapsed}/></div></aside>
    {mobileOpen && <div className="mobile-drawer" role="dialog" aria-modal="true"><div className="mobile-sheet"><div className="flex items-center gap-3 mb-8"><div className="brand-mark">e</div><b>EduMind</b><button className="icon-button ml-auto" aria-label="Close navigation" onClick={() => setMobileOpen(false)}><X size={18}/></button></div><SidebarNav onNavigate={() => setMobileOpen(false)}/><div className="mt-auto pt-6"><AccountMenu/></div></div></div>}
    <div className={`app-column ${collapsed ? 'md:ml-[76px]' : 'md:ml-[248px]'}`}><main className="page-enter mx-auto max-w-7xl px-5 py-8 sm:px-8 lg:px-12">{children}</main></div>
  </div>;
}
