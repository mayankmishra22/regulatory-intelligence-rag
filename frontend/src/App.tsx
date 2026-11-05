import { useCallback, useEffect, useState } from 'react'
import { BookOpen, Menu, PanelLeftClose, Plus } from 'lucide-react'
import { api, type Conversation, type Document } from './api/client'
import { DocumentLibrary } from './components/DocumentLibrary'
import { ChatPanel } from './components/ChatPanel'

export default function App() {
  const [documents, setDocuments] = useState<Document[]>([])
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    try { setDocuments(await api.documents()); setLoadError(null) }
    catch (err) { setLoadError(err instanceof Error ? err.message : 'Unable to load documents') }
  }, [])

  useEffect(() => {
    void refresh()
    void api.conversations().then(setConversations).catch(() => {})
    const timer = window.setInterval(() => { void refresh() }, 5000)
    return () => window.clearInterval(timer)
  }, [refresh])

  async function createConversation(): Promise<string> {
    const row = await api.newConversation()
    setConversations(old => [row, ...old])
    setSelectedId(row.id)
    return row.id
  }

  return <div className="app-shell">
    <aside className={`sidebar ${sidebarOpen ? '' : 'sidebar-hidden'}`}>
      <div className="brand"><div className="brand-mark"><BookOpen size={21}/></div><div><strong>REGULATORY</strong><span>INTELLIGENCE</span></div><button className="icon-button sidebar-close" aria-label="Close sidebar" onClick={() => setSidebarOpen(false)}><PanelLeftClose size={17}/></button></div>
      <DocumentLibrary documents={documents} onChanged={refresh}/>
      <div className="conversation-section"><div className="library-heading"><h3>Research sessions</h3><button className="icon-button" aria-label="New conversation" onClick={() => { setSelectedId(null) }}><Plus size={17}/></button></div>
        {conversations.slice(0, 15).map(c => <button className={`conversation-item ${selectedId === c.id ? 'active' : ''}`} key={c.id} onClick={() => { setSelectedId(c.id); setSidebarOpen(false) }}>{c.title}</button>)}
        {conversations.length === 0 && <p className="empty-note">No conversations yet.</p>}
      </div>
      <div className="sidebar-bottom"><span className="local-dot"/> PRIVATE LOCAL WORKSPACE</div>
    </aside>
    <div className="main-area">
      <button className="menu-toggle icon-button" aria-label="Toggle sidebar" onClick={() => setSidebarOpen(!sidebarOpen)}><Menu size={20}/></button>
      {loadError && <div className="alert global-alert" role="alert">{loadError}</div>}
      <ChatPanel conversationId={selectedId} onCreateConversation={createConversation}/>
    </div>
  </div>
}
