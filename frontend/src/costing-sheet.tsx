import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { apiRequest } from './auth'

type Basis = 'yard' | 'kg' | 'piece' | 'dozen'
type OrderRow = { id: number; order_no: string; client_name: string; style_no: string; currency: string; status: string }
type StartLine = { material_id: number; description: string; category: string; quantity: string; shrinkage_percent: string; price_basis: Basis; price_choices: Basis[] }
type Start = { pieces: number; unit_price: string; currency: string; smv: string | null; lines: StartLine[] }
type Result = {
  order_value: string; material_cost: string; washing: string; cm: string; additional: string
  planned_cost: string; planned_profit: string; cost_per_piece: string; profit_per_piece: string; is_loss: boolean
}
type SavedLine = { material_id: number | null; description: string; quantity: string; price: string; price_basis: Basis }
type Sheet = {
  id: number; version: number; status: string; pieces: number; wash_per_dozen: string; cm_method: 'per_dozen' | 'smv'
  cm_per_dozen: string | null; cost_per_minute: string | null; efficiency_percent: string | null
  additional_percent: string; exchange_rate_used: string; comment: string | null; lines: SavedLine[]; result: Result
}
type LineDraft = SavedLine & { choices: Basis[] }
type Draft = {
  lines: LineDraft[]; wash: string; method: 'per_dozen' | 'smv'; cmRate: string; minuteCost: string
  efficiency: string; additional: string; rate: string
}

const allBases: Basis[] = ['yard', 'kg', 'piece', 'dozen']
const canEdit = ['draft', 'returned']
const beforeConfirmed = ['inquiry', 'costed']

// "8680.100" becomes "8680.1", so the boxes are easier to read.
const plain = (value: string | null) => (value === null ? '' : String(Number(value)))
const money = (value: string | number) =>
  Number(value).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const lineAmount = (line: LineDraft) =>
  (Number(line.quantity) * Number(line.price)) / (line.price_basis === 'dozen' ? 12 : 1)

function newDraft(start: Start): Draft {
  return {
    lines: start.lines.map((line) => ({
      material_id: line.material_id, description: line.description, quantity: plain(line.quantity),
      price: '', price_basis: line.price_basis, choices: line.price_choices,
    })),
    wash: '0', method: 'per_dozen', cmRate: '', minuteCost: '', efficiency: '', additional: '0',
    rate: start.currency === 'BDT' ? '1' : '',
  }
}

function savedDraft(sheet: Sheet, start: Start): Draft {
  return {
    lines: sheet.lines.map((line) => ({
      ...line, quantity: plain(line.quantity), price: plain(line.price),
      choices: start.lines.find((item) => item.material_id === line.material_id)?.price_choices
        ?? (line.material_id === null ? allBases : [line.price_basis]),
    })),
    wash: plain(sheet.wash_per_dozen), method: sheet.cm_method, cmRate: plain(sheet.cm_per_dozen),
    minuteCost: plain(sheet.cost_per_minute), efficiency: plain(sheet.efficiency_percent),
    additional: plain(sheet.additional_percent), rate: plain(sheet.exchange_rate_used),
  }
}

/** What the API needs, or null while something is still empty. */
function toRequest(draft: Draft): string | null {
  const positive = (value: string) => Number(value) > 0
  const cmReady = draft.method === 'per_dozen'
    ? draft.cmRate !== '' : draft.minuteCost !== '' && positive(draft.efficiency)
  const linesReady = draft.lines.length > 0
    && draft.lines.every((line) => line.description.trim() && positive(line.quantity) && positive(line.price))
  if (!linesReady || !cmReady || !positive(draft.rate) || draft.wash === '' || draft.additional === '') return null
  return JSON.stringify({
    lines: draft.lines.map(({ material_id, description, quantity, price, price_basis }) => (
      { material_id, description: description.trim(), quantity, price, price_basis }
    )),
    wash_per_dozen: draft.wash,
    cm_method: draft.method,
    cm_per_dozen: draft.method === 'per_dozen' ? draft.cmRate : null,
    cost_per_minute: draft.method === 'smv' ? draft.minuteCost : null,
    efficiency_percent: draft.method === 'smv' ? draft.efficiency : null,
    additional_percent: draft.additional,
    exchange_rate_used: draft.rate,
  })
}

const message = (cause: unknown) => (cause instanceof Error ? cause.message : 'Something went wrong.')

export function CostingPage({ canPrepare }: { canPrepare: boolean }) {
  const [orders, setOrders] = useState<OrderRow[]>([])
  const [orderId, setOrderId] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    apiRequest<OrderRow[]>('/orders').then(setOrders).catch((cause) => setError(message(cause)))
  }, [])
  const order = orders.find((row) => row.id === Number(orderId))

  return <section className="paper-sheet orders-sheet">
    <header className="records-heading"><div><span className="eyebrow">Planned cost</span><h2 className="font-serif">Costing sheet</h2></div></header>
    <label className="records-field costing-order"><span>Order</span>
      <select className="auth-input" value={orderId} onChange={(event) => setOrderId(event.target.value)}>
        <option value="">Choose an order</option>
        {orders.map((row) => <option key={row.id} value={row.id}>{row.order_no} · {row.client_name} · {row.style_no} ({row.status.replaceAll('_', ' ')})</option>)}
      </select>
    </label>
    {error && <p className="records-error" role="alert">{error}</p>}
    {order && <OrderCosting canPrepare={canPrepare} key={order.id} order={order} />}
  </section>
}

function OrderCosting({ order, canPrepare }: { order: OrderRow; canPrepare: boolean }) {
  const [start, setStart] = useState<Start | null>(null)
  const [sheets, setSheets] = useState<Sheet[]>([])
  const [shown, setShown] = useState<Sheet | null>(null) // null means a new sheet
  const [draft, setDraft] = useState<Draft | null>(null)
  const [error, setError] = useState('')

  const orderOpen = beforeConfirmed.includes(order.status)
  const canStart = canPrepare && orderOpen && sheets.every((sheet) => sheet.status === 'approved')

  const load = useCallback(async () => {
    try {
      const [startRow, sheetRows] = await Promise.all([
        apiRequest<Start>(`/orders/${order.id}/costings/start`),
        apiRequest<Sheet[]>(`/orders/${order.id}/costings`),
      ])
      setStart(startRow)
      setSheets(sheetRows)
      setShown(sheetRows[0] ?? null)
      if (sheetRows[0]) setDraft(savedDraft(sheetRows[0], startRow))
      else setDraft(canPrepare && orderOpen ? newDraft(startRow) : null)
    } catch (cause) {
      setError(message(cause))
    }
  }, [order.id, canPrepare, orderOpen])
  useEffect(() => { void load() }, [load])

  if (error) return <p className="records-error" role="alert">{error}</p>
  if (!start) return <p className="records-empty">Loading…</p>

  return <>
    <div className="order-meta">
      <span>Pieces <strong>{start.pieces.toLocaleString()}</strong></span>
      <span>Unit price <strong>{start.currency} {money(start.unit_price)}</strong></span>
      <span>SMV <strong>{start.smv ? plain(start.smv) : 'not set'}</strong></span>
    </div>
    <div className="costing-versions">
      {sheets.map((sheet) => <button aria-pressed={shown?.id === sheet.id} className="records-edit" key={sheet.id} onClick={() => { setShown(sheet); setDraft(savedDraft(sheet, start)) }} type="button">Version {sheet.version} · {sheet.status}</button>)}
      {sheets.length > 0 && canStart && <button aria-pressed={shown === null} className="records-edit" onClick={() => { setShown(null); setDraft(newDraft(start)) }} type="button">+ New version</button>}
    </div>
    {draft
      ? <SheetForm draft={draft} editable={canPrepare && orderOpen && (shown === null || canEdit.includes(shown.status))} key={shown?.id ?? 'new'} onSaved={load} order={order} setDraft={setDraft} sheet={shown} start={start} />
      : <p className="records-empty">This order has no costing sheet.</p>}
  </>
}

type SheetFormProps = {
  order: OrderRow; start: Start; sheet: Sheet | null; draft: Draft; editable: boolean
  setDraft: (draft: Draft) => void; onSaved: () => Promise<void>
}

function SheetForm({ order, start, sheet, draft, editable, setDraft, onSaved }: SheetFormProps) {
  const [result, setResult] = useState<Result | null>(sheet?.result ?? null)
  const [busy, setBusy] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState('')
  const request = toRequest(draft)

  // The server does the real calculation, shortly after the last change.
  useEffect(() => {
    if (!editable) return
    if (request === null) { setResult(null); setError(''); return }
    let old = false
    const timer = window.setTimeout(() => {
      apiRequest<Result>(`/orders/${order.id}/costings/preview`, { method: 'POST', body: request })
        .then((reply) => { if (!old) { setResult(reply); setError('') } })
        .catch((cause) => { if (!old) { setResult(null); setError(message(cause)) } })
    }, 350)
    return () => { old = true; window.clearTimeout(timer) }
  }, [request, editable, order.id])

  const change = (values: Partial<Draft>) => { setSaved(false); setDraft({ ...draft, ...values }) }
  const changeLine = (index: number, values: Partial<LineDraft>) =>
    change({ lines: draft.lines.map((line, row) => (row === index ? { ...line, ...values } : line)) })
  const addOther = () => change({
    lines: [...draft.lines, { material_id: null, description: '', quantity: '1', price: '', price_basis: 'piece', choices: allBases }],
  })

  const save = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (request === null) { setError('Fill in every price, the CM rate and the exchange rate first.'); return }
    setBusy(true); setError('')
    try {
      if (sheet) await apiRequest(`/costings/${sheet.id}`, { method: 'PUT', body: request })
      else await apiRequest(`/orders/${order.id}/costings`, { method: 'POST', body: request })
      setSaved(true)
      await onSaved()
    } catch (cause) {
      setError(message(cause))
    } finally { setBusy(false) }
  }

  const numberBox = (label: string, value: string, set: (value: string) => void, step = '0.0001', max?: string) =>
    <label className="records-field"><span>{label}</span><input className="auth-input" max={max} min="0" required step={step} type="number" value={value} onChange={(event) => set(event.target.value)} /></label>

  return <form className="costing-form" onSubmit={(event) => void save(event)}>
    {sheet?.status === 'returned' && sheet.comment && <p className="costing-note">Returned: {sheet.comment}</p>}
    {/* A disabled fieldset makes every box inside it read-only. */}
    <fieldset disabled={!editable || busy}>
      <div className="records-table-wrap">
        <table className="records-table costing-table">
          <thead><tr><th>Material or cost</th><th>Quantity to book</th><th>Price ({order.currency})</th><th>Per</th><th className="is-number">Amount</th>{editable && <th aria-label="Remove" />}</tr></thead>
          <tbody>{draft.lines.map((line, index) => {
            const shrinkage = Number(start.lines.find((item) => item.material_id === line.material_id)?.shrinkage_percent ?? 0)
            return <tr key={index}>
              <td>{line.material_id === null
                ? <input aria-label="Name of the cost" className="auth-input" maxLength={120} placeholder="Other cost" required value={line.description} onChange={(event) => changeLine(index, { description: event.target.value })} />
                : <>{line.description}{shrinkage > 0 && <small>{shrinkage}% shrinkage in the BOM</small>}</>}</td>
              <td><input aria-label={`Quantity of ${line.description}`} className="auth-input" min="0.001" required step="0.001" type="number" value={line.quantity} onChange={(event) => changeLine(index, { quantity: event.target.value })} /></td>
              <td><input aria-label={`Price of ${line.description}`} className="auth-input" min="0.0001" required step="0.0001" type="number" value={line.price} onChange={(event) => changeLine(index, { price: event.target.value })} /></td>
              <td><select aria-label={`Price basis of ${line.description}`} className="auth-input" value={line.price_basis} onChange={(event) => changeLine(index, { price_basis: event.target.value as Basis })}>{line.choices.map((basis) => <option key={basis}>{basis}</option>)}</select></td>
              <td className="is-number font-mono">{line.price === '' ? '—' : money(lineAmount(line))}</td>
              {editable && <td><button className="records-remove" onClick={() => change({ lines: draft.lines.filter((_, row) => row !== index) })} type="button">Remove</button></td>}
            </tr>
          })}</tbody>
        </table>
      </div>
      {editable && <p className="costing-hint">Quantities are in yards, kg or pieces. When the price is per dozen, still enter pieces. <button className="records-edit" onClick={addOther} type="button">+ Other cost</button></p>}
      {editable && <KnitHelper draft={draft} onUse={(index, quantity) => changeLine(index, { quantity })} start={start} />}
      <div className="orders-form">
        <label className="records-field"><span>CM (Cut and Make) method</span><select className="auth-input" value={draft.method} onChange={(event) => change({ method: event.target.value as Draft['method'] })}><option value="per_dozen">Rate per dozen</option><option disabled={start.smv === null} value="smv">From SMV{start.smv === null ? ' (style has none)' : ''}</option></select></label>
        {draft.method === 'per_dozen'
          ? numberBox(`CM per dozen (${order.currency})`, draft.cmRate, (cmRate) => change({ cmRate }))
          : <>
            {numberBox(`Cost per minute (${order.currency})`, draft.minuteCost, (minuteCost) => change({ minuteCost }))}
            {numberBox('Efficiency %', draft.efficiency, (efficiency) => change({ efficiency }), '0.001', '100')}
          </>}
        {numberBox(`Washing per dozen (${order.currency})`, draft.wash, (wash) => change({ wash }))}
        {numberBox('Additional charge, % of order value', draft.additional, (additional) => change({ additional }), '0.001', '100')}
        {order.currency !== 'BDT' && numberBox(`Taka for 1 ${order.currency}`, draft.rate, (rate) => change({ rate }), '0.000001')}
      </div>
    </fieldset>

    {result ? <ResultPanel currency={order.currency} result={result} /> : editable && <p className="costing-hint">Fill in every price, the CM rate and the exchange rate to see the result.</p>}
    {error && <p className="records-error" role="alert">{error}</p>}
    {editable && <div className="records-actions">
      <button className="btn-primary" disabled={busy} type="submit">{busy ? 'Saving…' : sheet ? 'Save changes' : 'Save as draft'}</button>
      {saved && <span role="status">Saved</span>}
    </div>}
  </form>
}

function ResultPanel({ result, currency }: { result: Result; currency: string }) {
  const rows: [string, string][] = [
    ['Materials and other costs', result.material_cost], ['Washing', result.washing], ['CM', result.cm],
    ['Additional charge', result.additional], ['Planned cost', result.planned_cost], ['Order value', result.order_value],
  ]
  return <div aria-live="polite" className={`costing-result${result.is_loss ? ' is-loss' : ''}`}>
    {result.is_loss && <p className="costing-warning" role="alert">Warning: this order is planned at a loss.</p>}
    <dl>
      {rows.map(([label, amount]) => <div key={label}><dt>{label}</dt><dd>{money(amount)}</dd></div>)}
      <div className="costing-profit"><dt>{result.is_loss ? 'Planned loss' : 'Planned profit'}</dt><dd>{currency} {money(result.planned_profit)}</dd></div>
    </dl>
    <p>Per piece: cost {currency} {money(result.cost_per_piece)}, {result.is_loss ? 'loss' : 'profit'} {currency} {money(result.profit_per_piece)}</p>
  </div>
}

const knitFields = [
  ['body_length', 'Body length (cm)'], ['sleeve_length', 'Sleeve length (cm)'], ['length_allowance', 'Length allowance (cm)'],
  ['half_chest', 'Half chest (cm)'], ['chest_allowance', 'Chest allowance (cm)'], ['gsm', 'GSM (grams per square metre)'],
] as const

/** Works out knit fabric in kg from the garment's measurements, then puts it on a kg line. */
function KnitHelper({ draft, start, onUse }: { draft: Draft; start: Start; onUse: (index: number, quantity: string) => void }) {
  const [sizes, setSizes] = useState<Record<string, string>>({})
  const [target, setTarget] = useState('')
  const [reply, setReply] = useState<{ kg_per_dozen: string; quantity: string } | null>(null)
  const [error, setError] = useState('')
  const kgLines = draft.lines.map((line, index) => ({ line, index })).filter(({ line }) => line.price_basis === 'kg')
  if (kgLines.length === 0) return null
  const index = target === '' ? kgLines[0].index : Number(target)

  const calculate = async () => {
    const material = start.lines.find((line) => line.material_id === draft.lines[index]?.material_id)
    try {
      setReply(await apiRequest('/costing/knit-fabric', {
        method: 'POST',
        body: JSON.stringify({ ...sizes, pieces: start.pieces, shrinkage_percent: material?.shrinkage_percent ?? 0 }),
      }))
      setError('')
    } catch (cause) {
      setReply(null); setError(message(cause))
    }
  }

  return <details className="costing-knit">
    <summary>Work out knit fabric from measurements</summary>
    <div className="orders-form">
      <label className="records-field"><span>Fabric line</span><select className="auth-input" value={index} onChange={(event) => { setTarget(event.target.value); setReply(null) }}>{kgLines.map((item) => <option key={item.index} value={item.index}>{item.line.description || 'Other cost'}</option>)}</select></label>
      {knitFields.map(([name, label]) => <label className="records-field" key={name}><span>{label}</span><input className="auth-input" min="0" step="any" type="number" value={sizes[name] ?? ''} onChange={(event) => { setSizes({ ...sizes, [name]: event.target.value }); setReply(null) }} /></label>)}
      <div className="records-actions">
        <button className="btn-secondary" disabled={knitFields.some(([name]) => !sizes[name])} onClick={() => void calculate()} type="button">Calculate</button>
        {reply && <><span>{plain(reply.kg_per_dozen)} kg per dozen, {Number(reply.quantity).toLocaleString()} kg to book</span><button className="records-edit" onClick={() => onUse(index, plain(reply.quantity))} type="button">Use this quantity</button></>}
        {error && <span className="records-error" role="alert">{error}</span>}
      </div>
    </div>
  </details>
}
