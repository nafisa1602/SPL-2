import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { apiRequest } from './auth'

type Client = { id: number; company_name: string }
type Style = { id: number; style_no: string; description: string }
type OrderItem = { id: number; size: string; colour: string; pieces: number }
type Order = {
  id: number; order_no: string; client_id: number; client_name: string; style_id: number; style_no: string
  unit_price: number; currency: string; delivery_date: string; status: string; created_at: string; items: OrderItem[]
}
type ItemDraft = { size: string; colour: string; pieces: string }
type StatusHistory = { id: number; old_status: string | null; new_status: string; changed_by_name: string; changed_at: string }
const nextStatus: Record<string, string[]> = {
  inquiry: ['costed', 'cancelled'], costed: ['inquiry', 'confirmed', 'cancelled'],
  confirmed: ['material_sourcing', 'cancelled'], material_sourcing: ['in_production', 'cancelled'],
  in_production: ['quality_check', 'cancelled'], quality_check: ['shipped', 'in_production', 'cancelled'],
  shipped: ['paid'], paid: ['closed'], closed: [], cancelled: [],
}

export function OrderManagement({ canCreate, role }: { canCreate: boolean; role: string }) {
  const [orders, setOrders] = useState<Order[]>([])
  const [clients, setClients] = useState<Client[]>([])
  const [styles, setStyles] = useState<Style[]>([])
  const [orderNo, setOrderNo] = useState('')
  const [clientId, setClientId] = useState('')
  const [styleId, setStyleId] = useState('')
  const [unitPrice, setUnitPrice] = useState('')
  const [currency, setCurrency] = useState('USD')
  const [deliveryDate, setDeliveryDate] = useState('')
  const [items, setItems] = useState<ItemDraft[]>([{ size: '', colour: '', pieces: '' }])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [appliedSearch, setAppliedSearch] = useState('')
  const [appliedStatus, setAppliedStatus] = useState('')
  const [history, setHistory] = useState<Record<number, StatusHistory[]>>({})
  const [openHistory, setOpenHistory] = useState<number[]>([])

  const refresh = useCallback(async () => {
    try {
      const params = new URLSearchParams()
      if (appliedSearch.trim()) params.set('q', appliedSearch.trim())
      if (appliedStatus) params.set('status', appliedStatus)
      const query = params.size ? `?${params.toString()}` : ''
      const orderRows = await apiRequest<Order[]>(`/orders${query}`)
      let clientRows: Client[] = []
      let styleRows: Style[] = []
      if (canCreate) {
        [clientRows, styleRows] = await Promise.all([
          apiRequest<Client[]>('/records/clients'), apiRequest<Style[]>('/records/styles'),
        ])
      }
      setOrders(orderRows)
      setClients(clientRows)
      setStyles(styleRows)
      setError('')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not load orders.')
    }
  }, [appliedSearch, appliedStatus, canCreate])
  useEffect(() => { void refresh() }, [refresh])

  const reset = () => {
    setOrderNo(''); setClientId(''); setStyleId(''); setUnitPrice(''); setCurrency('USD'); setDeliveryDate('')
    setItems([{ size: '', colour: '', pieces: '' }])
  }
  const changeItem = (index: number, change: Partial<ItemDraft>) => setItems((current) => current.map((item, row) => row === index ? { ...item, ...change } : item))
  const applySearch = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setAppliedSearch(search)
    setAppliedStatus(statusFilter)
  }
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setBusy(true); setError('')
    try {
      await apiRequest<Order>('/orders', {
        method: 'POST',
        body: JSON.stringify({
          order_no: orderNo.trim(), client_id: Number(clientId), style_id: Number(styleId),
          unit_price: Number(unitPrice), currency: currency.toUpperCase(), delivery_date: deliveryDate,
          items: items.map((item) => ({ size: item.size.trim(), colour: item.colour.trim(), pieces: Number(item.pieces) })),
        }),
      })
      reset()
      await refresh()
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not create the order.')
    } finally { setBusy(false) }
  }
  const changeStatus = async (orderId: number, next: string) => {
    if (!next) return
    setBusy(true); setError('')
    try {
      await apiRequest<Order>(`/orders/${orderId}/status`, { method: 'POST', body: JSON.stringify({ status: next }) })
      setHistory((current) => { const updated = { ...current }; delete updated[orderId]; return updated })
      await refresh()
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not update the order status.')
    } finally { setBusy(false) }
  }
  const toggleHistory = async (orderId: number) => {
    if (openHistory.includes(orderId)) {
      setOpenHistory((current) => current.filter((id) => id !== orderId))
      return
    }
    try {
      const entries = await apiRequest<StatusHistory[]>(`/orders/${orderId}/status-history`)
      setHistory((current) => ({ ...current, [orderId]: entries }))
      setOpenHistory((current) => [...current, orderId])
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not load status history.')
    }
  }
  const statusesForRole = (status: string) => {
    const possible = nextStatus[status] ?? []
    if (role === 'administrator' || role === 'management') return possible
    const allowed = role === 'merchandiser' ? ['inquiry', 'costed', 'confirmed', 'material_sourcing', 'cancelled']
      : role === 'production_officer' ? ['in_production', 'quality_check']
        : role === 'commercial_officer' ? ['shipped', 'paid']
          : role === 'accountant' ? ['paid', 'closed'] : []
    return possible.filter((item) => allowed.includes(item))
  }
  const totalPieces = (order: Order) => order.items.reduce((total, item) => total + item.pieces, 0)
  const localToday = new Date()
  localToday.setMinutes(localToday.getMinutes() - localToday.getTimezoneOffset())
  const minDeliveryDate = localToday.toISOString().slice(0, 10)

  return <section className="paper-sheet orders-sheet">
    <header className="records-heading"><div><span className="eyebrow">Order register</span><h2 className="font-serif">Orders</h2></div><span className="ink-stamp ink-stamp--teal">{orders.length} orders</span></header>
    <form className="orders-search" onSubmit={applySearch}>
      <label className="records-field"><span>Search orders</span><input className="auth-input" placeholder="Order number, client, style, size, or colour" value={search} onChange={(event) => setSearch(event.target.value)} /></label>
      <label className="records-field"><span>Status</span><select className="auth-input" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="">All statuses</option>{Object.keys(nextStatus).map((item) => <option key={item} value={item}>{item.replaceAll('_', ' ')}</option>)}</select></label>
      <button className="btn-primary" type="submit">Search</button>
    </form>
    {canCreate && <form className="orders-form" onSubmit={(event) => void submit(event)}>
      <label className="records-field"><span>Order number</span><input className="auth-input" maxLength={50} required value={orderNo} onChange={(event) => setOrderNo(event.target.value)} /></label>
      <label className="records-field"><span>Client</span><select className="auth-input" required value={clientId} onChange={(event) => setClientId(event.target.value)}><option value="">Choose client</option>{clients.map((client) => <option key={client.id} value={client.id}>{client.company_name}</option>)}</select></label>
      <label className="records-field"><span>Style</span><select className="auth-input" required value={styleId} onChange={(event) => setStyleId(event.target.value)}><option value="">Choose style</option>{styles.map((style) => <option key={style.id} value={style.id}>{style.style_no} · {style.description}</option>)}</select></label>
      <label className="records-field"><span>Unit price</span><input className="auth-input" min="0.0001" required step="0.0001" type="number" value={unitPrice} onChange={(event) => setUnitPrice(event.target.value)} /></label>
      <label className="records-field"><span>Currency</span><input className="auth-input" maxLength={3} minLength={3} required value={currency} onChange={(event) => setCurrency(event.target.value.toUpperCase())} /></label>
      <label className="records-field"><span>Delivery date</span><input className="auth-input" min={minDeliveryDate} required type="date" value={deliveryDate} onChange={(event) => setDeliveryDate(event.target.value)} /></label>
      <div className="order-item-editor"><div className="bom-editor-heading"><h3 className="font-serif">Size and colour quantities</h3><button className="records-edit" onClick={() => setItems([...items, { size: '', colour: '', pieces: '' }])} type="button">+ Add variant</button></div>
        {items.map((item, index) => <div className="order-item-row" key={index}>
          <label className="records-field"><span>Size</span><input className="auth-input" required value={item.size} onChange={(event) => changeItem(index, { size: event.target.value })} /></label>
          <label className="records-field"><span>Colour</span><input className="auth-input" required value={item.colour} onChange={(event) => changeItem(index, { colour: event.target.value })} /></label>
          <label className="records-field"><span>Pieces</span><input className="auth-input" min="1" required step="1" type="number" value={item.pieces} onChange={(event) => changeItem(index, { pieces: event.target.value })} /></label>
          {items.length > 1 && <button className="records-remove" onClick={() => setItems(items.filter((_, row) => row !== index))} type="button">Remove</button>}
        </div>)}
      </div>
      <div className="records-actions"><button className="btn-primary" disabled={busy || clients.length === 0 || styles.length === 0} type="submit">{busy ? 'Saving order…' : 'Create order'}</button></div>
    </form>}
    {error && <p className="records-error" role="alert">{error}</p>}
    <div className="order-list">
      {orders.map((order) => <article className="order-card" key={order.id}>
        <header><div><span className="font-mono">ORDER / {order.order_no}</span><h3 className="font-serif">{order.client_name}</h3></div><span className="order-status">{order.status.replaceAll('_', ' ')}</span></header>
        <div className="order-meta"><span>Style <strong>{order.style_no}</strong></span><span>Delivery <strong>{order.delivery_date}</strong></span><span>Unit price <strong>{order.currency} {Number(order.unit_price).toFixed(2)}</strong></span><span>Total pieces <strong>{totalPieces(order).toLocaleString()}</strong></span></div>
        <div className="order-variants">{order.items.map((item) => <span key={item.id}>{item.size} / {item.colour}<strong>{item.pieces.toLocaleString()} pcs</strong></span>)}</div>
        <div className="order-card-actions">
          {statusesForRole(order.status).length > 0 && <label className="records-field"><span>Move order to</span><select className="auth-input" disabled={busy} value="" onChange={(event) => void changeStatus(order.id, event.target.value)}><option value="">Choose next status</option>{statusesForRole(order.status).map((item) => <option key={item} value={item}>{item.replaceAll('_', ' ')}</option>)}</select></label>}
          <button className="records-edit" onClick={() => void toggleHistory(order.id)} type="button">{openHistory.includes(order.id) ? 'Hide history' : 'Status history'}</button>
        </div>
        {openHistory.includes(order.id) && <ol className="order-history">{(history[order.id] ?? []).map((entry) => <li key={entry.id}><span>{entry.old_status ? `${entry.old_status.replaceAll('_', ' ')} → ` : ''}{entry.new_status.replaceAll('_', ' ')}</span><small>{entry.changed_by_name} · {new Date(entry.changed_at).toLocaleString()}</small></li>)}</ol>}
      </article>)}
      {orders.length === 0 && <p className="records-empty">No orders yet. Enter the first order above.</p>}
    </div>
  </section>
}
