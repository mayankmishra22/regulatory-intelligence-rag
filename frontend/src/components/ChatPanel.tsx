import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ArrowUp, BookOpenText, CheckCircle2, ExternalLink, MessageCircle, ShieldCheck, Sparkles } from 'lucide-react'
import { api, type Citation, type Message } from '../api/client'

type Props = { conversationId: string | null; onCreateConversation: () => Promise<string> }

function Sources({ citations }: { citations: Citation[] }) {
  if (!citations.length) return null
  return <div className="sources">
    <span className="sources-title"><BookOpenText size={14}/> Source evidence</span>
    {citations.map(c => <details key={`${c.source_id}-${c.chunk_id}`}>
      <summary><span className="source-tag">{c.source_id}</span><span className="source-name">{c.document_title}</span><span>p. {c.page_number}</span></summary>
      <p>{c.excerpt}</p>
      {c.document_id && <a target="_blank" rel="noreferrer" href={`/v1/documents/${c.document_id}/file#page=${c.page_number}`}>Open PDF at page {c.page_number} <ExternalLink size={12}/></a>}
    </details>)}
  </div>
}

export function ChatPanel({ conversationId, onCreateConversation }: Props) {
  const [messages, setMessages] = useState<Message[]>([])
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const end = useRef<HTMLDivElement>(null)

  useEffect(() => {
    let active = true
    if (!conversationId) { setMessages([]); return }
    setMessages([])
    void api.messages(conversationId).then(rows => { if (active) setMessages(rows) }).catch(err => {
      if (active) setError(err instanceof Error ? err.message : 'Could not load messages')
    })
    return () => { active = false }
  }, [conversationId])

  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages, loading])

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!question.trim() || loading) return
    const text = question.trim()
    setQuestion('')
    setError(null)
    setLoading(true)
    const temp: Message = { id: `pending-${Date.now()}`, role: 'user', content: text, created_at: new Date().toISOString(), citations: [] }
    setMessages(old => [...old, temp])
    try {
      const id = conversationId ?? await onCreateConversation()
      const result = await api.ask(id, text)
      setMessages(old => [...old.filter(m => m.id !== temp.id), temp, {
        id: result.message_id, role: 'assistant', content: result.answer,
        created_at: new Date().toISOString(), citations: result.citations,
      }])
    } catch (err) {
      setMessages(old => old.filter(m => m.id !== temp.id))
      setQuestion(text)
      setError(err instanceof Error ? err.message : 'Could not answer your question')
    } finally { setLoading(false) }
  }

  return <main className="chat-panel">
    <div className="chat-topbar"><div><span className="eyebrow">EVIDENCE-BASED RESEARCH</span><h1>Regulatory intelligence</h1></div><span className="local-chip"><span className="local-dot"/> Local-first</span></div>
    <div className="chat-scroll">
      {messages.length === 0 && !loading && <div className="welcome">
        <div className="welcome-icon"><Sparkles size={27}/></div>
        <h2>Answers backed by your documents.</h2>
        <p>Upload a regulatory circular or policy document and ask a question. Every answer requires traceable source evidence.</p>
        <div className="trust-points"><span><ShieldCheck size={16}/> Grounded in your PDFs</span><span><BookOpenText size={16}/> Page-level citations</span><span><CheckCircle2 size={16}/> No paid API required</span></div>
        <div className="suggestions"><span>TRY ASKING</span>
          {['What are the main obligations described?', 'Which sections mention deadlines?', 'Summarize the key compliance requirements.'].map(s => <button key={s} onClick={() => setQuestion(s)}>{s}</button>)}
        </div>
      </div>}
      {messages.map(m => <div key={m.id} className={`message message-${m.role}`}>
        <div className="message-avatar">{m.role === 'assistant' ? <Sparkles size={16}/> : <MessageCircle size={16}/>}</div>
        <div className="message-body"><span className="message-author">{m.role === 'assistant' ? 'Regulatory Intelligence' : 'You'}</span><p>{m.content}</p>{m.role === 'assistant' && <Sources citations={m.citations}/>}</div>
      </div>)}
      {loading && <div className="message message-assistant"><div className="message-avatar"><Sparkles size={16}/></div><div className="message-body"><span className="message-author">Regulatory Intelligence</span><p className="thinking">Searching evidence and drafting an answer…</p></div></div>}
      <div ref={end}/>
    </div>
    <div className="composer-wrap">{error && <div className="alert" role="alert">{error}</div>}
      <form className="composer" onSubmit={e => void send(e)}>
        <textarea aria-label="Ask a question" value={question} onChange={e => setQuestion(e.target.value)} placeholder="Ask a question about your documents…" rows={2} onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); e.currentTarget.form?.requestSubmit() } }}/>
        <button type="submit" disabled={loading || !question.trim()} aria-label="Send question"><ArrowUp size={20}/></button>
      </form><p className="disclaimer">AI-generated research assistance, not legal advice. Verify critical regulatory decisions against original sources.</p>
    </div>
  </main>
}
