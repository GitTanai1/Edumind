import { useState } from 'react';
import { ArrowRight, CheckCircle2, RotateCcw } from 'lucide-react';
import * as api from '../../api';

export default function FlashcardDeck({ cards = [], onDeckComplete }) {
  const [index, setIndex] = useState(0); const [revealed, setRevealed] = useState(false); const [completed, setCompleted] = useState(false); const [saving, setSaving] = useState(false);
  const card = cards[index];
  const review = async rating => {
    if (!card || saving) return;
    setSaving(true);
    try {
      await api.reviewCard(card.id, rating);
      if (index + 1 >= cards.length) { setCompleted(true); onDeckComplete?.(); } else { setIndex(current => current + 1); setRevealed(false); }
    } finally { setSaving(false); }
  };
  if (!cards.length) return <section className="reference-card text-center py-16"><CheckCircle2 size={36} className="mx-auto text-[var(--accent-brand)] mb-3"/><h2 className="text-xl font-semibold">No reviews due</h2><p className="text-sm text-[var(--text-secondary)] mt-2">Generate cards from a lesson or document, then come back here to review them.</p></section>;
  if (completed) return <section className="flashcard-complete"><CheckCircle2 size={38}/><h2>Review complete</h2><p>You reviewed {cards.length} card{cards.length === 1 ? '' : 's'}. Their next review dates are saved.</p><button className="btn-pill-secondary" onClick={() => { setIndex(0); setRevealed(false); setCompleted(false); }}><RotateCcw size={14}/> Review again</button></section>;
  return <section className="flashcard-review-screen"><header><span>Card {index + 1} of {cards.length}</span><span>{card.concept}</span></header><article className={`flashcard-single ${revealed ? 'is-revealed' : ''}`}><p className="eyebrow">{revealed ? 'Answer' : 'Question'}</p><h2>{revealed ? card.back : card.front}</h2></article>{!revealed ? <button className="btn-pill-primary flashcard-reveal" onClick={() => setRevealed(true)}>See answer <ArrowRight size={15}/></button> : <div className="flashcard-ratings"><p>How well did you remember it?</p><div><button disabled={saving} onClick={() => review('again')}>Again</button><button disabled={saving} onClick={() => review('hard')}>Hard</button><button disabled={saving} className="is-primary" onClick={() => review('good')}>{saving ? 'Saving...' : 'Good · Next'}</button><button disabled={saving} onClick={() => review('easy')}>Easy</button></div></div>}</section>;
}
