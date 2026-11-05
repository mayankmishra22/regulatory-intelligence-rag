import { useRef, useState } from 'react'
import { FileText, LoaderCircle, RefreshCw, Trash2, UploadCloud } from 'lucide-react'
import { api, type Document } from '../api/client'

type Props = {
  documents: Document[]
  onChanged: () => Promise<void>
}

export function DocumentLibrary({ documents, onChanged }: Props) {
  const input = useRef<HTMLInputElement>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function upload(file?: File) {
    if (!file) return
    setBusy(true)
    setError(null)
    try {
      await api.upload(file)
      await onChanged()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed')
    } finally {
      setBusy(false)
      if (input.current) input.current.value = ''
    }
  }

  async function act(id: string, action: 'retry' | 'delete') {
    setError(null)
    try {
      if (action === 'delete') {
        if (!window.confirm('Remove this document and its search index?')) return
        await api.remove(id)
      } else await api.retry(id)
      await onChanged()
    } catch (err) { setError(err instanceof Error ? err.message : 'Operation failed') }
  }

  return (
    <section className="library" aria-label="Document library">
      <div className="section-title"><span className="eyebrow">YOUR WORKSPACE</span><h2>Document library</h2></div>
      <button className="upload-area" disabled={busy} onClick={() => input.current?.click()}>
        {busy ? <LoaderCircle className="spin" size={23} /> : <UploadCloud size={23} />}
        <span><strong>{busy ? 'Uploading…' : 'Add regulatory PDF'}</strong><small>Text PDFs · max 15 MB</small></span>
      </button>
      <input ref={input} type="file" accept=".pdf,application/pdf" hidden onChange={e => void upload(e.target.files?.[0])} />
      {error && <p className="alert" role="alert">{error}</p>}
      <div className="library-heading"><h3>Files <span className="count">{documents.length}</span></h3><button className="icon-button" aria-label="Refresh files" onClick={() => void onChanged()}><RefreshCw size={16}/></button></div>
      <div className="documents-list">
        {documents.length === 0 && <p className="empty-note">No documents yet. Upload a PDF to begin.</p>}
        {documents.map(doc => <div className="document-row" key={doc.id}>
          <div className="file-icon"><FileText size={17}/></div>
          <div className="file-info">
            <a className="file-name" title={doc.filename} href={`/v1/documents/${doc.id}/file`} target="_blank" rel="noreferrer">{doc.title}</a>
            <span className={`status status-${doc.status}`}>
              {doc.status}{doc.page_count ? ` · ${doc.page_count} pages` : ''}
            </span>
            {doc.error && <small className="file-error">{doc.error}</small>}
          </div>
          <div className="file-actions">
            {doc.status === 'failed' && <button title="Retry processing" className="icon-button" onClick={() => void act(doc.id, 'retry')}><RefreshCw size={15}/></button>}
            <button title="Delete document" className="icon-button" onClick={() => void act(doc.id, 'delete')}><Trash2 size={15}/></button>
          </div>
        </div>)}
      </div>
      <p className="library-footnote">All processing happens on your machine. Never upload confidential company documents.</p>
    </section>
  )
}
