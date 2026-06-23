import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { askQuestion, getSummary, getQuiz, getFlashcards } from '../api'

export default function Chat() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState('chat')
  const [toolResult, setToolResult] = useState('')
  const [toolLoading, setToolLoading] = useState(false)
  const messagesEndRef = useRef(null)
  const { documentId } = useParams()
  const navigate = useNavigate()

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleAsk = async () => {
    if (!input.trim()) return

    const question = input
    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: question }])
    setLoading(true)

    try {
      const res = await askQuestion(parseInt(documentId), question)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: res.data.answer,
        sources: res.data.sources
      }])
    } catch (err) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, something went wrong. Please try again.'
      }])
    } finally {
      setLoading(false)
    }
  }

  const handleTool = async (tool) => {
    setToolLoading(true)
    setToolResult('')
    try {
      let res
      if (tool === 'summary') res = await getSummary(parseInt(documentId))
      if (tool === 'quiz') res = await getQuiz(parseInt(documentId))
      if (tool === 'flashcards') res = await getFlashcards(parseInt(documentId))

      if (tool === 'summary') setToolResult(res.data.summary)
      if (tool === 'quiz') setToolResult(res.data.quiz)
      if (tool === 'flashcards') {
        setToolResult(res.data.flashcards.map(f =>
          `Q: ${f.question}\nA: ${f.answer}`
        ).join('\n\n'))
      }
    } catch (err) {
      setToolResult('Something went wrong. Please try again.')
    } finally {
      setToolLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-950 text-white flex flex-col">
      <nav className="bg-gray-900 border-b border-gray-800 px-6 py-4 flex justify-between items-center">
        <h1 className="text-xl font-bold text-blue-400">EduMind</h1>
        <button
          onClick={() => navigate('/dashboard')}
          className="text-gray-400 hover:text-white text-sm"
        >
          ← Back to Dashboard
        </button>
      </nav>

      <div className="flex border-b border-gray-800">
        {['chat', 'summary', 'quiz', 'flashcards'].map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-6 py-3 text-sm font-semibold capitalize transition-colors ${
              activeTab === tab
                ? 'text-blue-400 border-b-2 border-blue-400'
                : 'text-gray-400 hover:text-white'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {activeTab === 'chat' ? (
        <div className="flex flex-col flex-1 max-w-3xl mx-auto w-full px-6 py-4">
          <div className="flex-1 overflow-y-auto space-y-4 mb-4">
            {messages.length === 0 && (
              <p className="text-gray-500 text-center mt-12">
                Ask a question about your document
              </p>
            )}
            {messages.map((msg, i) => (
              <div
                key={i}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-2xl px-4 py-3 rounded-2xl text-sm leading-relaxed ${
                    msg.role === 'user'
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-800 text-gray-100'
                  }`}
                >
                  {msg.content}
                  {msg.sources && (
                    <p className="text-xs text-gray-400 mt-2">
                      Sources: {msg.sources.join(', ')}
                    </p>
                  )}
                </div>
              </div>
            ))}
            {loading && (
              <div className="flex justify-start">
                <div className="bg-gray-800 px-4 py-3 rounded-2xl text-sm text-gray-400">
                  Thinking...
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="flex gap-3">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleAsk()}
              placeholder="Ask a question about your document..."
              className="flex-1 bg-gray-800 text-white px-4 py-3 rounded-xl border border-gray-700 focus:outline-none focus:border-blue-500 text-sm"
            />
            <button
              onClick={handleAsk}
              disabled={loading}
              className="bg-blue-600 hover:bg-blue-700 px-6 py-3 rounded-xl font-semibold text-sm transition-colors disabled:opacity-50"
            >
              Send
            </button>
          </div>
        </div>
      ) : (
        <div className="max-w-3xl mx-auto w-full px-6 py-8">
          <button
            onClick={() => handleTool(activeTab)}
            disabled={toolLoading}
            className="bg-blue-600 hover:bg-blue-700 px-6 py-3 rounded-lg font-semibold text-sm transition-colors disabled:opacity-50 mb-6"
          >
            {toolLoading ? 'Generating...' : `Generate ${activeTab}`}
          </button>

          {toolResult && (
            <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 whitespace-pre-wrap text-sm text-gray-200 leading-relaxed">
              {toolResult}
            </div>
          )}
        </div>
      )}
    </div>
  )
}