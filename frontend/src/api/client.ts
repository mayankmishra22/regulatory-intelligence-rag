export type Document = {
  id: string
  collection_id: string
  filename: string
  title: string
  sha256: string
  size_bytes: number
  page_count: number | null
  status: 'queued' | 'processing' | 'ready' | 'failed'
  error: string | null
  created_at: string
}

export type Conversation = {
  id: string
  collection_id: string
  title: string
  created_at: string
}

export type Citation = {
  source_id: string
  chunk_id: string | null
  document_id: string | null
  document_title: string
  page_number: number
  excerpt: string
}

export type Message = {
  id: string
  role: 'user' | 'assistant'
  content: string
  created_at: string
  citations: Citation[]
}

export type Answer = {
  message_id: string
  answer: string
  insufficient_evidence: boolean
  citations: Citation[]
  query_run_id: string
  retrieval_ms: number
  generation_ms: number
  input_tokens: number | null
  output_tokens: number | null
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)
  if (!response.ok) {
    let detail = `Request failed (${response.status})`
    try {
      const body = await response.json() as { detail?: string | { msg: string }[] }
      if (typeof body.detail === 'string') detail = body.detail
      else if (Array.isArray(body.detail)) detail = body.detail.map(x => x.msg).join(', ')
    } catch { /* Keep generic error on invalid server response. */ }
    if (response.status === 503) detail += ' — make sure Ollama is running and models are downloaded.'
    throw new Error(detail)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export const api = {
  documents: () => request<Document[]>('/v1/documents'),
  upload: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<Document>('/v1/documents', { method: 'POST', body: form })
  },
  retry: (id: string) => request<Document>(`/v1/documents/${id}/retry`, { method: 'POST' }),
  remove: (id: string) => request<void>(`/v1/documents/${id}`, { method: 'DELETE' }),
  conversations: () => request<Conversation[]>('/v1/conversations'),
  newConversation: () => request<Conversation>('/v1/conversations', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title: 'New research session' }),
  }),
  messages: (id: string) => request<Message[]>(`/v1/conversations/${id}/messages`),
  ask: (id: string, question: string) => request<Answer>(`/v1/conversations/${id}/messages`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  }),
}
