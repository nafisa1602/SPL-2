import { useCallback, useEffect, useMemo, useState } from 'react'
import { apiRequest } from './auth'

type RecordRow = { id: number; [key: string]: unknown }
type Field = { name: string; label: string; kind?: 'text' | 'email' | 'number' | 'select'; options?: { value: string; label: string }[] }
type ResourceConfig = { title: string; endpoint: string; fields: Field[]; columns: { key: string; label: string }[]; lookup?: string }
type Unit = { id: number; name: string }
type Material = { id: number; name: string; unit_name: string }
type BomItem = { material_id: number; consumption: string; consumption_basis: 'per_piece' | 'per_dozen'; shrinkage_percent: string }
type Style = { id: number; style_no: string; description: string; smv: number | null; hs_code: string | null; bom_items: (BomItem & { material_name: string; unit_name: string })[] }

const configs: Record<string, ResourceConfig> = {
  clients: {
    title: 'Clients', endpoint: '/clients',
    fields: [
      { name: 'company_name', label: 'Company name' }, { name: 'country', label: 'Country' },
      { name: 'contact_person', label: 'Contact person' }, { name: 'email', label: 'Email', kind: 'email' },
    ],
    columns: [{ key: 'company_name', label: 'Company' }, { key: 'country', label: 'Country' }, { key: 'contact_person', label: 'Contact' }, { key: 'email', label: 'Email' }],
  },
  suppliers: {
    title: 'Suppliers', endpoint: '/suppliers',
    fields: [{ name: 'name', label: 'Supplier name' }, { name: 'country', label: 'Country' }],
    columns: [{ key: 'name', label: 'Supplier' }, { key: 'country', label: 'Country' }],
  },
  units: {
    title: 'Units', endpoint: '/units',
    fields: [{ name: 'name', label: 'Unit name', options: undefined }], columns: [{ key: 'name', label: 'Unit' }],
  },
  materials: {
    title: 'Materials', endpoint: '/materials', lookup: '/units',
    fields: [
      { name: 'name', label: 'Material name' },
      { name: 'category', label: 'Category', kind: 'select', options: [
        { value: 'fabric', label: 'Fabric' }, { value: 'trim', label: 'Trim' }, { value: 'packing', label: 'Packing' },
      ] },
      { name: 'unit_id', label: 'Unit', kind: 'select' }, { name: 'hs_code', label: 'HS code' },
    ],
    columns: [{ key: 'name', label: 'Material' }, { key: 'category', label: 'Category' }, { key: 'unit_name', label: 'Unit' }, { key: 'hs_code', label: 'HS code' }],
  },
  'production-lines': {
    title: 'Production lines', endpoint: '/production-lines',
    fields: [{ name: 'name', label: 'Line name' }], columns: [{ key: 'name', label: 'Production line' }],
  },
}

function valueText(value: unknown) {
  return value === null || value === undefined || value === '' ? '—' : String(value)
}

function RecordManager({ config }: { config: ResourceConfig }) {
  const [rows, setRows] = useState<RecordRow[]>([])
  const [units, setUnits] = useState<Unit[]>([])
  const [values, setValues] = useState<Record<string, string>>({})
  const [editing, setEditing] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const refresh = useCallback(async () => {
    try {
      const result = await apiRequest<RecordRow[]>(`/records${config.endpoint}`)
      setRows(result)
      if (config.lookup) setUnits(await apiRequest<Unit[]>(`/records${config.lookup}`))
      setError('')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not load records.')
    }
  }, [config])
  useEffect(() => { void refresh() }, [refresh])

  const beginEdit = (row: RecordRow) => {
    const next: Record<string, string> = {}
    for (const field of config.fields) next[field.name] = row[field.name] == null ? '' : String(row[field.name])
    setValues(next)
    setEditing(row.id)
    setError('')
  }
  const clear = () => { setValues({}); setEditing(null) }
  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    const body: Record<string, unknown> = { ...values }
    for (const field of config.fields) {
      if (field.kind === 'number' || field.name === 'unit_id') body[field.name] = Number(values[field.name])
      if (values[field.name] === '' && ['email', 'contact_person', 'hs_code'].includes(field.name)) body[field.name] = null
    }
    try {
      await apiRequest(`/records${config.endpoint}${editing ? `/${editing}` : ''}`, {
        method: editing ? 'PATCH' : 'POST', body: JSON.stringify(body),
      })
      clear()
      await refresh()
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not save record.')
    } finally { setBusy(false) }
  }

  return <section className="paper-sheet records-sheet">
    <div className="records-heading"><div><span className="eyebrow">Reference file</span><h2 className="font-serif">{config.title}</h2></div><span className="ink-stamp ink-stamp--teal">{rows.length} records</span></div>
    <form className="records-form" onSubmit={(event) => void submit(event)}>
      {config.fields.map((field) => <label className="records-field" key={field.name}><span>{field.label}</span>
        {field.kind === 'select' ? <select className="auth-input" required value={values[field.name] ?? ''} onChange={(event) => setValues({ ...values, [field.name]: event.target.value })}>
          <option value="">Choose {field.label.toLowerCase()}</option>
          {(field.name === 'unit_id' ? units.map((unit) => ({ value: String(unit.id), label: unit.name })) : field.options ?? []).map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
        </select> : <input className="auth-input" type={field.kind ?? 'text'} required={!['contact_person', 'email', 'hs_code'].includes(field.name)} value={values[field.name] ?? ''} onChange={(event) => setValues({ ...values, [field.name]: event.target.value })} />}
      </label>)}
      <div className="records-actions"><button className="btn-primary" disabled={busy} type="submit">{busy ? 'Saving…' : editing ? 'Save changes' : `Add ${config.title.toLowerCase().replace(/s$/, '')}`}</button>{editing && <button className="btn-secondary" onClick={clear} type="button">Cancel edit</button>}</div>
    </form>
    {error && <p className="records-error" role="alert">{error}</p>}
    <div className="records-table-wrap"><table className="records-table"><thead><tr>{config.columns.map((column) => <th key={column.key}>{column.label}</th>)}<th>Action</th></tr></thead><tbody>
      {rows.map((row) => <tr key={row.id}>{config.columns.map((column) => <td key={column.key}>{valueText(row[column.key])}</td>)}<td><button className="records-edit" onClick={() => beginEdit(row)} type="button">Edit</button></td></tr>)}
      {rows.length === 0 && <tr><td colSpan={config.columns.length + 1} className="records-empty">No records yet. Add the first one above.</td></tr>}
    </tbody></table></div>
  </section>
}

function StylesAndBom() {
  const [styles, setStyles] = useState<Style[]>([])
  const [materials, setMaterials] = useState<Material[]>([])
  const [styleNo, setStyleNo] = useState('')
  const [description, setDescription] = useState('')
  const [smv, setSmv] = useState('')
  const [hsCode, setHsCode] = useState('')
  const [bom, setBom] = useState<BomItem[]>([{ material_id: 0, consumption: '', consumption_basis: 'per_piece', shrinkage_percent: '0' }])
  const [editing, setEditing] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const refresh = useCallback(async () => {
    try {
      const [styleRows, materialRows] = await Promise.all([
        apiRequest<Style[]>('/records/styles'), apiRequest<Material[]>('/records/materials'),
      ])
      setStyles(styleRows)
      setMaterials(materialRows)
      setError('')
    } catch (cause) { setError(cause instanceof Error ? cause.message : 'Could not load styles.') }
  }, [])
  useEffect(() => { void refresh() }, [refresh])
  const clear = () => { setStyleNo(''); setDescription(''); setSmv(''); setHsCode(''); setBom([{ material_id: 0, consumption: '', consumption_basis: 'per_piece', shrinkage_percent: '0' }]); setEditing(null) }
  const beginEdit = (style: Style) => {
    setEditing(style.id); setStyleNo(style.style_no); setDescription(style.description)
    setSmv(style.smv == null ? '' : String(style.smv)); setHsCode(style.hs_code ?? '')
    setBom(style.bom_items.map(({ material_id, consumption, consumption_basis, shrinkage_percent }) => ({ material_id, consumption: String(consumption), consumption_basis, shrinkage_percent: String(shrinkage_percent ?? 0) })))
  }
  const changeBom = (index: number, patch: Partial<BomItem>) => setBom((current) => current.map((item, row) => row === index ? { ...item, ...patch } : item))
  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault(); setBusy(true); setError('')
    try {
      const payload = { style_no: styleNo, description, smv: smv ? Number(smv) : null, hs_code: hsCode || null,
        bom_items: bom.map((item) => ({ ...item, material_id: Number(item.material_id), consumption: Number(item.consumption), shrinkage_percent: Number(item.shrinkage_percent) })) }
      await apiRequest(`/records/styles${editing ? `/${editing}` : ''}`, { method: editing ? 'PATCH' : 'POST', body: JSON.stringify(payload) })
      clear(); await refresh()
    } catch (cause) { setError(cause instanceof Error ? cause.message : 'Could not save style.') }
    finally { setBusy(false) }
  }
  return <section className="paper-sheet records-sheet">
    <div className="records-heading"><div><span className="eyebrow">Style library</span><h2 className="font-serif">Styles &amp; BOM</h2></div><span className="ink-stamp ink-stamp--teal">{styles.length} styles</span></div>
    <form className="style-form" onSubmit={(event) => void submit(event)}>
      <label className="records-field"><span>Style number</span><input className="auth-input" required value={styleNo} onChange={(event) => setStyleNo(event.target.value)} /></label>
      <label className="records-field style-description"><span>Description</span><input className="auth-input" required value={description} onChange={(event) => setDescription(event.target.value)} /></label>
      <label className="records-field"><span>SMV (minutes per piece)</span><input className="auth-input" min="0.001" step="0.001" type="number" value={smv} onChange={(event) => setSmv(event.target.value)} /></label>
      <label className="records-field"><span>HS code</span><input className="auth-input" value={hsCode} onChange={(event) => setHsCode(event.target.value)} /></label>
      <div className="bom-editor"><div className="bom-editor-heading"><h3 className="font-serif">Bill of materials</h3><button className="records-edit" onClick={() => setBom([...bom, { material_id: 0, consumption: '', consumption_basis: 'per_piece', shrinkage_percent: '0' }])} type="button">+ Add material</button></div>
        {bom.map((item, index) => <div className="bom-row" key={index}>
          <label className="records-field"><span>Material</span><select className="auth-input" required value={item.material_id || ''} onChange={(event) => changeBom(index, { material_id: Number(event.target.value) })}><option value="">Choose material</option>{materials.map((material) => <option key={material.id} value={material.id}>{material.name} · {material.unit_name}</option>)}</select></label>
          <label className="records-field"><span>Consumption</span><input className="auth-input" min="0.001" step="0.001" required type="number" value={item.consumption} onChange={(event) => changeBom(index, { consumption: event.target.value })} /></label>
          <label className="records-field"><span>Basis</span><select className="auth-input" value={item.consumption_basis} onChange={(event) => changeBom(index, { consumption_basis: event.target.value as BomItem['consumption_basis'] })}><option value="per_piece">Per piece</option><option value="per_dozen">Per dozen</option></select></label>
          <label className="records-field"><span>Shrinkage (%)</span><input className="auth-input" max="99.999" min="0" required step="0.001" type="number" value={item.shrinkage_percent} onChange={(event) => changeBom(index, { shrinkage_percent: event.target.value })} /></label>
          {bom.length > 1 && <button aria-label="Remove BOM row" className="records-remove" onClick={() => setBom(bom.filter((_, row) => row !== index))} type="button">Remove</button>}
        </div>)}
      </div>
      <div className="records-actions"><button className="btn-primary" disabled={busy || materials.length === 0} type="submit">{busy ? 'Saving…' : editing ? 'Save style' : 'Add style'}</button>{editing && <button className="btn-secondary" onClick={clear} type="button">Cancel edit</button>}</div>
    </form>
    {error && <p className="records-error" role="alert">{error}</p>}
    <div className="style-card-list">{styles.map((style) => <article className="style-card" key={style.id}><div className="style-card-title"><div><span className="font-mono">STYLE / {style.style_no}</span><h3 className="font-serif">{style.description}</h3></div><button className="records-edit" onClick={() => beginEdit(style)} type="button">Edit</button></div><div className="style-card-meta"><span>SMV <strong>{style.smv ?? '—'}</strong></span><span>HS code <strong>{style.hs_code || '—'}</strong></span></div><ul className="bom-list">{style.bom_items.map((item) => <li key={item.material_id}><span>{item.material_name} ({item.unit_name})</span><strong>{item.consumption} / {item.consumption_basis === 'per_piece' ? 'piece' : 'dozen'} · {item.shrinkage_percent}% shrinkage</strong></li>)}</ul></article>)}{styles.length === 0 && <p className="records-empty">No styles saved yet.</p>}</div>
  </section>
}

export function BasicRecordsPage({ page }: { page: string }) {
  const resource = useMemo(() => configs[page], [page])
  return resource ? <RecordManager config={resource} /> : page === 'styles-and-bom' ? <StylesAndBom /> : null
}
