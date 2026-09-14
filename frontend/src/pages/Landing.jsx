import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { SignedIn, SignedOut, SignInButton } from '@clerk/clerk-react';
import { ArrowRight, BookOpen } from 'lucide-react';

const features = [
  ['Learn anything', 'Build a thoughtful path around any goal.', '/learn', '/icons/artificial-intelligence.png'],
  ['My courses', 'Return to the lessons already in motion.', '/courses', '/icons/lesson.png'],
  ['Study planner', 'Turn a deadline into a calm daily rhythm.', '/planner', '/icons/address-book.png'],
  ['My library', 'Bring your notes and documents into the room.', '/library', '/icons/add-document.png'],
];

export default function Landing() {
  const navigate = useNavigate(); const [goal, setGoal] = useState(''); const [imageLoaded, setImageLoaded] = useState(false);
  const startLearning = () => navigate(`/learn?goal=${encodeURIComponent(goal || 'Learn something new')}`);
  return <div className="landing-page">
    <SignedOut><nav className="public-nav"><div className="flex items-center gap-3"><img className="brand-logo-image" src="/edumind-mark.svg" alt=""/><b>EduMind</b></div><SignInButton mode="modal"><button className="btn-pill-primary text-xs">Sign in or create account <ArrowRight size={14}/></button></SignInButton></nav></SignedOut>
    <section className="landing-hero"><div className="landing-copy"><p className="eyebrow">An AI learning operating system</p><h1>Make learning feel <em>possible</em> again.</h1><p className="hero-body">Tell EduMind what you want to learn. It creates a visual path, finds real resources, helps you practise, and remembers what to review next.</p><div className="goal-box"><label htmlFor="goal">What would you like to learn?</label><div><input id="goal" value={goal} onChange={event => setGoal(event.target.value)} onKeyDown={event => event.key === 'Enter' && startLearning()} placeholder="e.g. Understand machine learning"/><button onClick={startLearning} aria-label="Create a learning path"><ArrowRight size={18}/></button></div></div><p className="hero-note">Try: “Prepare for my DBMS exam” or “Learn React in 30 days”</p><SignedOut><div className="signin-explainer"><b>New to EduMind?</b><span>Sign in once to save your roadmaps, courses, documents, and learning progress.</span><SignInButton mode="modal"><button>Continue with email or Google <ArrowRight size={14}/></button></SignInButton></div></SignedOut></div><div className={`hero-image-wrap ${imageLoaded ? 'image-ready' : 'image-loading'}`}><img onLoad={() => setImageLoaded(true)} src="/images/editorial-study-hero.png" alt="A calm study desk with books, notebook, and olive branch"/><div className="image-caption"><span className="caption-dot"/>Your learning space, at your pace</div></div></section>
    <section className="feature-intro"><p className="eyebrow">How EduMind works</p><h2>Plan. Learn. Practise. Remember.</h2><p>Start with a goal or your own material, then move forward with one clear next step.</p></section>
    <section className="feature-grid">{features.map(([title, description, path, icon]) => <button className="feature-card" key={title} onClick={() => navigate(path)}><span className="feature-icon"><img src={icon} alt=""/></span><span><b>{title}</b><small>{description}</small></span><ArrowRight size={16} className="feature-arrow"/></button>)}</section>
    <SignedIn><section className="landing-footer-cta"><BookOpen size={20}/><span>Ready when you are.</span><button onClick={() => navigate('/courses')}>Continue learning <ArrowRight size={15}/></button></section></SignedIn>
  </div>;
}
