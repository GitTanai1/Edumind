import { useQuery } from '@tanstack/react-query';
import { Repeat } from 'lucide-react';
import * as api from '../api';
import FlashcardDeck from '../components/practice/FlashcardDeck';

export default function Practice() {
  const cards = useQuery({ queryKey: ['due'], queryFn: () => api.dueCards().then(response => response.data) });
  if (cards.isLoading) return <div className="reference-card p-8">Loading reviews…</div>;
  if (cards.isError) return <div className="reference-card p-8"><h1 className="h1-title">Reviews unavailable</h1><button className="btn-pill-primary mt-4" onClick={() => cards.refetch()}>Try again</button></div>;
  return <div className="max-w-4xl mx-auto space-y-6"><header className="pb-4 border-b border-[var(--border-subtle)]"><p className="eyebrow">Practice</p><h1 className="h1-title">Spaced repetition review</h1><p className="text-sm text-[var(--text-secondary)] mt-2">{cards.data.length} card{cards.data.length === 1 ? '' : 's'} due now.</p></header>{cards.data.length ? <FlashcardDeck cards={cards.data} onDeckComplete={() => cards.refetch()}/> : <section className="reference-card p-10 text-center"><Repeat className="mx-auto text-[var(--accent-brand)]"/><h2 className="text-xl font-semibold mt-4">You’re caught up</h2><p className="text-sm text-[var(--text-secondary)] mt-2">There are no flashcards due right now.</p></section>}</div>;
}
