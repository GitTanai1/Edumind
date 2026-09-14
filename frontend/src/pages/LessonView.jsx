import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, CheckCircle2, ExternalLink, MessageCircle } from 'lucide-react';
import * as api from '../api';

function InlineMarkdown({ text }) {
  const parts = String(text || '').split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, index) => part.startsWith('**') ? <strong key={index}>{part.slice(2, -2)}</strong> : part.startsWith('`') ? <code key={index}>{part.slice(1, -1)}</code> : part);
}

function readerParagraphs(text) {
  const sentences = String(text).match(/[^.!?]+[.!?]+(?:\s|$)|[^.!?]+$/g) || [String(text)];
  const paragraphs = []; let current = '';
  sentences.forEach(sentence => {
    const next = `${current} ${sentence}`.trim();
    if (current && (next.length > 420 || current.split(/[.!?]/).length > 3)) { paragraphs.push(current); current = sentence.trim(); }
    else current = next;
  });
  if (current) paragraphs.push(current);
  return paragraphs;
}

function MarkdownArticle({ content }) {
  const lines = String(content || '').replace(/\r\n/g, '\n').split('\n');
  const nodes = []; let paragraph = []; let list = []; let listType = null;
  const flushParagraph = () => { if (paragraph.length) { readerParagraphs(paragraph.join(' ')).forEach((item, index) => nodes.push(<p key={`p-${nodes.length}-${index}`}><InlineMarkdown text={item}/></p>)); paragraph = []; } };
  const flushList = () => { if (list.length) { const Tag = listType === 'ol' ? 'ol' : 'ul'; nodes.push(<Tag key={`l-${nodes.length}`}>{list.map((item, index) => <li key={index}><InlineMarkdown text={item}/></li>)}</Tag>); list = []; listType = null; } };
  lines.forEach((raw, index) => { const line = raw.trim(); const heading = line.match(/^(#{1,4})\s+(.+)$/); const bullet = line.match(/^[-*+]\s+(.+)$/); const ordered = line.match(/^\d+[.)]\s+(.+)$/);
    if (heading) { flushParagraph(); flushList(); const level = Math.min(4, heading[1].length); const Tag = `h${level}`; nodes.push(<Tag key={`h-${index}`}><InlineMarkdown text={heading[2]}/></Tag>); return; }
    if (bullet || ordered) { flushParagraph(); const nextType = ordered ? 'ol' : 'ul'; if (listType && listType !== nextType) flushList(); listType = nextType; list.push((bullet || ordered)[1]); return; }
    if (!line) { flushParagraph(); flushList(); return; }
    paragraph.push(line);
  });
  flushParagraph(); flushList();
  return <div className="document-markdown">{nodes}</div>;
}

function QuizPanel({ quiz, answers, setAnswers, result, submit, attempts }) {
  if (!quiz) return null;
  return <div className="mt-5 space-y-4">{quiz.questions.map((item, index) => <fieldset className="quiz-question" key={item.id}><legend>{index + 1}. {item.question}</legend><div className="quiz-options">{item.options.map((option, optionIndex) => <label className="quiz-option" key={optionIndex}><input type="radio" name={item.id} checked={answers[item.id] === optionIndex} onChange={() => setAnswers(previous => ({ ...previous, [item.id]: optionIndex }))}/>{option}</label>)}</div></fieldset>)}<button onClick={() => submit.mutate()} disabled={submit.isPending || Object.keys(answers).length !== quiz.questions.length} className="btn-pill-primary">{submit.isPending ? 'Scoring...' : 'Submit answers'}</button>{result && <div className="rounded-xl border border-[var(--border-medium)] p-4"><b>{result.score} / {result.total} correct</b>{result.results.map(item => <p className="text-sm mt-2" key={item.question_id}>{item.correct ? 'Correct.' : 'Review:'} {item.explanation}</p>)}</div>}<div className="quiz-history">{attempts.isLoading ? 'Loading attempt history...' : attempts.data?.length ? `${attempts.data.length} saved attempt${attempts.data.length === 1 ? '' : 's'} · Latest score: ${attempts.data[0].score}/${attempts.data[0].total}` : 'Your submitted quiz attempts are saved here.'}</div></div>;
}

export default function LessonView() {
  const { courseId, lessonId } = useParams(); const navigate = useNavigate(); const client = useQueryClient();
  const [question, setQuestion] = useState(''); const [answer, setAnswer] = useState(''); const [quiz, setQuiz] = useState(null); const [answers, setAnswers] = useState({}); const [result, setResult] = useState(null); const [flashcardCount, setFlashcardCount] = useState(0);
  const lesson = useQuery({ queryKey: ['lesson', lessonId], queryFn: () => api.getLesson(lessonId).then(response => response.data) });
  const tutor = useMutation({ mutationFn: () => api.tutor(lessonId, question), onSuccess: response => setAnswer(response.data.answer) });
  const complete = useMutation({ mutationFn: () => api.completeLesson(lessonId), onSuccess: () => { client.invalidateQueries({ queryKey: ['lesson', lessonId] }); client.invalidateQueries({ queryKey: ['course', courseId] }); client.invalidateQueries({ queryKey: ['dashboard'] }); } });
  const createQuiz = useMutation({ mutationFn: () => api.lessonQuiz(lessonId), onSuccess: response => { setQuiz(response.data); setResult(null); setAnswers({}); } });
  const attempts = useQuery({ queryKey: ['quiz-attempts', quiz?.id], queryFn: () => api.getQuizAttempts(quiz.id).then(response => response.data), enabled: Boolean(quiz?.id) });
  const submit = useMutation({ mutationFn: () => api.submitQuiz(quiz.id, answers), onSuccess: response => { setResult(response.data); attempts.refetch(); client.invalidateQueries({ queryKey: ['analytics'] }); } });
  const createCards = useMutation({ mutationFn: () => api.lessonCards(lessonId), onSuccess: response => setFlashcardCount(response.data.length) });
  useEffect(() => { const startedAt = Date.now(); return () => { const seconds = Math.round((Date.now() - startedAt) / 1000); if (seconds >= 60) api.recordStudyTime(lessonId, seconds).catch(() => undefined); }; }, [lessonId]);
  if (lesson.isLoading) return <div className="reference-card p-8">Opening lesson...</div>;
  if (lesson.isError) return <div className="reference-card p-8"><h1 className="h1-title">Lesson unavailable</h1><button className="btn-pill-primary mt-4" onClick={() => lesson.refetch()}>Try again</button></div>;
  const data = lesson.data;
  return <div className="max-w-6xl mx-auto space-y-6"><button onClick={() => navigate(`/courses/${courseId}`)} className="text-link"><ArrowLeft size={15}/> Back to course</button><div className="grid lg:grid-cols-3 gap-6"><main className="lg:col-span-2 space-y-6"><section className="reference-card p-6 sm:p-8"><p className="eyebrow">{data.estimated_minutes || 30} minute lesson</p><h1 className="h1-title mt-1">{data.title}</h1><p className="text-sm text-[var(--text-secondary)] mt-3">{data.summary}</p>{data.learning_objectives?.length > 0 && <ul className="mt-5 text-sm space-y-1">{data.learning_objectives.map(item => <li key={item}>{item}</li>)}</ul>}</section>{data.document_article && <section className="reference-card p-6 sm:p-8"><p className="eyebrow">Your document article</p><h2 className="text-xl font-semibold">Retrieved for this topic</h2><MarkdownArticle content={data.document_article.content}/><div className="mt-5 flex flex-wrap gap-2">{data.document_article.sources.map(source => <span className="rounded-lg border border-[var(--border-medium)] px-2 py-1 text-xs" key={`${source.page}-${source.snippet}`}>{source.filename} · page {source.page}</span>)}</div></section>}<section className="reference-card p-6 sm:p-8"><h2 className="text-xl font-semibold">Lesson explanation</h2><div className="text-sm leading-7 text-[var(--text-secondary)] whitespace-pre-wrap mt-4">{data.explanation || 'Use the retrieved document article above, or ask the tutor for a guided explanation.'}</div><button disabled={complete.isPending || data.status === 'COMPLETED'} onClick={() => complete.mutate()} className="btn-pill-primary mt-6 flex gap-2"><CheckCircle2 size={16}/>{data.status === 'COMPLETED' ? 'Lesson completed' : 'Mark lesson complete'}</button></section><section className="reference-card p-6"><div className="flex justify-between gap-3 items-center"><div><h2 className="text-xl font-semibold">Knowledge check</h2><p className="text-sm text-[var(--text-secondary)]">Answers are scored on the server and every attempt is saved.</p></div><button className="btn-pill-secondary" disabled={createQuiz.isPending} onClick={() => createQuiz.mutate()}>{createQuiz.isPending ? 'Creating...' : 'Take quiz'}</button></div><QuizPanel quiz={quiz} answers={answers} setAnswers={setAnswers} result={result} submit={submit} attempts={attempts}/></section><section className="reference-card p-6"><div className="flex justify-between gap-3 items-center"><div><h2 className="text-xl font-semibold">Flashcards</h2><p className="text-sm text-[var(--text-secondary)]">Cards open in a focused, one-at-a-time review workspace.</p></div>{flashcardCount ? <button className="btn-pill-primary" onClick={() => navigate('/practice')}>Open flashcards ({flashcardCount})</button> : <button className="btn-pill-secondary" disabled={createCards.isPending} onClick={() => createCards.mutate()}>{createCards.isPending ? 'Creating...' : 'Generate flashcards'}</button>}</div></section></main><aside className="space-y-6"><section className="reference-card p-5"><h2 className="font-semibold flex gap-2"><MessageCircle size={17}/> AI tutor</h2><textarea value={question} onChange={event => setQuestion(event.target.value)} placeholder="Ask about this lesson..." className="w-full mt-3" rows={4}/><button disabled={!question.trim() || tutor.isPending} onClick={() => tutor.mutate()} className="btn-pill-primary mt-3">{tutor.isPending ? 'Thinking...' : 'Ask tutor'}</button>{answer && <div className="mt-4 p-3 rounded-xl bg-[var(--bg-subtle)] text-sm whitespace-pre-wrap">{answer}</div>}</section><section className="reference-card p-5"><h2 className="font-semibold">Resources</h2>{data.resources?.length ? <div className="mt-3 space-y-3">{data.resources.map(resource => <article className="rounded-xl bg-[var(--bg-subtle)] p-3" key={resource.id}><b className="text-sm block">{resource.title}</b><p className="text-xs text-[var(--text-muted)] mt-1">{resource.source}</p><a className="text-link mt-2" href={resource.url} target="_blank" rel="noopener noreferrer">Open resource <ExternalLink size={13}/></a></article>)}</div> : <p className="text-sm text-[var(--text-secondary)] mt-2">Relevant videos are added when you open a document-course topic.</p>}</section></aside></div></div>;
}
