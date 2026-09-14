import { useEffect, useRef, useState } from 'react';
import { useClerk, useUser } from '@clerk/clerk-react';
import { ChevronUp, CircleHelp, LogOut, Moon, Settings, UserRound } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

const initials = (name = '') => name.split(' ').map(part => part[0]).join('').slice(0, 2).toUpperCase() || 'U';

export default function AccountMenu({ collapsed = false }) {
  const { user } = useUser(); const { signOut } = useClerk(); const navigate = useNavigate();
  const [open, setOpen] = useState(false); const container = useRef(null);
  const name = user?.fullName || user?.firstName || 'Your account'; const email = user?.primaryEmailAddress?.emailAddress || '';
  useEffect(() => { const close = event => { if (!container.current?.contains(event.target)) setOpen(false); }; const key = event => { if (event.key === 'Escape') setOpen(false); }; document.addEventListener('mousedown', close); document.addEventListener('keydown', key); return () => { document.removeEventListener('mousedown', close); document.removeEventListener('keydown', key); }; }, []);
  const go = path => { navigate(path); setOpen(false); };
  return <div className="account-menu" ref={container}>
    {open && <div className="account-popover" role="menu" aria-label="Account menu"><div className="account-summary"><Avatar user={user}/><div className="min-w-0"><b>{name}</b><span>{email || 'Manage your learning space'}</span></div></div><div className="account-menu-group"><button onClick={() => go('/profile')}><UserRound size={16}/>Profile</button><button onClick={() => go('/settings')}><Settings size={16}/>Settings</button><button onClick={() => go('/settings#appearance')}><Moon size={16}/>Appearance</button></div><div className="account-menu-group"><button onClick={() => window.open('mailto:support@edumind.app')}><CircleHelp size={16}/>Help & support</button></div><div className="account-menu-group"><button className="account-logout" onClick={() => signOut({ redirectUrl: '/' })}><LogOut size={16}/>Log out</button></div></div>}
    <button className={`account-trigger ${collapsed ? 'account-collapsed' : ''}`} onClick={() => setOpen(value => !value)} aria-haspopup="menu" aria-expanded={open} title={collapsed ? name : undefined}><Avatar user={user}/>{!collapsed && <span className="account-label"><b>{name}</b><small>{email || 'Your account'}</small></span>}{!collapsed && <ChevronUp size={15} className={open ? '' : 'rotate-180'} />}</button>
  </div>;
}
function Avatar({ user }) { const name = user?.fullName || user?.firstName || ''; return user?.imageUrl ? <img className="account-avatar" src={user.imageUrl} alt=""/> : <span className="account-avatar account-avatar-fallback">{initials(name)}</span>; }
