import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { apiRequest } from './auth'

type AuditEntry = {
  user_id: number | null
  user_name: string | null
  action: string
  table: string
  record_id: number
  old: unknown
  new: unknown
  time: string
}

type Filters = { q: string; action: string; table_name: string }

function showValue(value: unknown) {
  if (value === null || value === undefined) return '—'
  return JSON.stringify(value, null, 2)
}

export function AuditTrail() {
  const [entries, setEntries] = useState<AuditEntry[]>([])
  const [filters, setFilters] = useState<Filters>({ q: '', action: '', table_name: '' })
  const [applied, setApplied] = useState<Filters>({ q: '', action: '', table_name: '' })
  const [offset, setOffset] = useState(0)
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')

  const refresh = useCallback(async (nextFilters: Filters, nextOffset: number) => {
    setBusy(true)
    setError('')
    const params = new URLSearchParams({ limit: '100', offset: String(nextOffset) })
    if (nextFilters.q.trim()) params.set('q', nextFilters.q.trim())
    if (nextFilters.action) params.set('action', nextFilters.action)
    if (nextFilters.table_name.trim()) params.set('table_name', nextFilters.table_name.trim())
    try {
      setEntries(await apiRequest<AuditEntry[]>(`/audit-logs?${params.toString()}`))
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not load audit entries.')
      setEntries([])
    } finally { setBusy(false) }
  }, [])

  useEffect(() => { void refresh(applied, offset) }, [applied, offset, refresh])
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setOffset(0)
    setApplied(filters)
  }
  const reset = () => {
    const empty = { q: '', action: '', table_name: '' }
    setFilters(empty)
    setApplied(empty)
    setOffset(0)
  }

  return <section className="paper-sheet audit-panel">
    <header className="records-heading"><div><span className="eyebrow">Change register</span><h2 className="font-serif">Audit trail</h2></div><span className="ink-stamp ink-stamp--teal">Newest first</span></header>
    <form className="audit-filter-form" onSubmit={submit}>
      <label className="records-field audit-search-field"><span>Search records, people, or changes</span><input className="auth-input" onChange={(event) => setFilters({ ...filters, q: event.target.value })} placeholder="Name, table, record ID, or changed value" value={filters.q} /></label>
      <label className="records-field"><span>Action</span><select className="auth-input" onChange={(event) => setFilters({ ...filters, action: event.target.value })} value={filters.action}><option value="">All actions</option><option value="create">Created</option><option value="update">Updated</option><option value="delete">Deleted</option></select></label>
      <label className="records-field"><span>Table</span><input className="auth-input" onChange={(event) => setFilters({ ...filters, table_name: event.target.value })} placeholder="e.g. users" value={filters.table_name} /></label>
      <div className="audit-filter-actions"><button className="btn-primary" disabled={busy} type="submit">Search</button><button className="btn-secondary" onClick={reset} type="button">Clear</button></div>
    </form>
    {error && <p className="records-error" role="alert">{error}</p>}
    <div aria-live="polite" className="audit-result-label">{busy ? 'Loading entries…' : `${entries.length} entries shown`}</div>
    <div className="audit-entry-list">
      {!busy && entries.map((entry, index) => <article className="audit-entry" key={`${entry.user_id}-${entry.table}-${entry.record_id}-${entry.time}-${index}`}>
        <div className="audit-entry-summary"><span className={`audit-action audit-action--${entry.action}`}>{entry.action}</span><div className="audit-entry-title"><strong>{entry.table} / #{entry.record_id}</strong><span>by {entry.user_name ?? (entry.user_id ? `user ${entry.user_id}` : 'system')}</span></div><time dateTime={entry.time}>{new Date(entry.time).toLocaleString()}</time></div>
        <div className="audit-change-grid"><div><span>Before</span><pre>{showValue(entry.old)}</pre></div><div><span>After</span><pre>{showValue(entry.new)}</pre></div></div>
      </article>)}
      {!busy && entries.length === 0 && !error && <p className="records-empty">No matching audit entries.</p>}
    </div>
    <nav aria-label="Audit result pages" className="audit-pagination"><button className="btn-secondary" disabled={offset === 0 || busy} onClick={() => setOffset(Math.max(0, offset - 100))} type="button">Newer entries</button><span className="font-mono">Page {Math.floor(offset / 100) + 1}</span><button className="btn-secondary" disabled={entries.length < 100 || busy} onClick={() => setOffset(offset + 100)} type="button">Older entries</button></nav>
  </section>
}
