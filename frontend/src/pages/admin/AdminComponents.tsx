import { useState } from 'react'
import { api } from '../../api'
import type { Category, Component, ComponentInput, Specs } from '../../api/types'
import { Icon } from '../../components/Icon'
import { Modal } from '../../components/Modal'
import { Pagination } from '../../components/Pagination'
import { useToast } from '../../components/Toast'
import { EmptyState, ErrorState, PageHead, Spinner } from '../../components/ui'
import { useDebounced, useFetch } from '../../hooks/useFetch'
import { formatPrice } from '../../lib/format'

/* ---------- редактор характеристик ---------- */

type SpecRow = { key: string; value: string }

const toRows = (specs: Specs): SpecRow[] =>
  Object.entries(specs).map(([key, v]) => ({ key, value: Array.isArray(v) ? v.join(', ') : String(v) }))

function fromRows(rows: SpecRow[]): Specs {
  const out: Specs = {}
  for (const { key, value } of rows) {
    const k = key.trim()
    const v = value.trim()
    if (!k || !v) continue
    if (/^-?\d+(\.\d+)?$/.test(v)) out[k] = Number(v)
    else if (v === 'true' || v === 'false') out[k] = v === 'true'
    else if (v.includes(',')) out[k] = v.split(',').map(x => x.trim()).filter(Boolean)
    else out[k] = v
  }
  return out
}

/* ---------- форма ---------- */

function ComponentForm({ item, categories, onClose, onSaved }: {
  item: Component | null; categories: Category[]; onClose: () => void; onSaved: () => void
}) {
  const toast = useToast()
  const [f, setF] = useState({
    category_id: item?.category_id ?? categories[0]?.id ?? 0,
    name: item?.name ?? '', brand: item?.brand ?? '', sku: item?.sku ?? '',
    cost: item?.cost_price ?? '', threshold: String(item?.low_stock_threshold ?? 5),
    price: item ? String(Number(item.price)) : '', stock: '0',
    description: item?.description ?? '', image_url: item?.image_url ?? '', is_active: item?.is_active ?? true,
  })
  const [rows, setRows] = useState<SpecRow[]>(item ? toRows(item.specs) : [])
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
    setF(prev => ({ ...prev, [k]: e.target.type === 'checkbox' ? (e.target as HTMLInputElement).checked : e.target.value }))

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!f.name.trim() || !f.brand.trim() || !f.sku.trim()) return setError('Заполните название, бренд и артикул')
    if (!(Number(f.price) > 0)) return setError('Цена должна быть больше нуля')
    const data: ComponentInput = {
      category_id: Number(f.category_id), name: f.name.trim(), brand: f.brand.trim(), sku: f.sku.trim(),
      cost_price: f.cost.trim() || null, low_stock_threshold: Number(f.threshold),
      price: Number(f.price), description: f.description.trim() || null, image_url: f.image_url.trim() || null,
      specs: fromRows(rows), is_active: f.is_active,
    }
    setSaving(true); setError(null)
    try {
      if (item) await api.admin.updateComponent(item.id, data)
      else await api.admin.createComponent({ ...data, stock_quantity: Math.max(0, Number(f.stock) || 0) })
      toast(item ? 'Изменения сохранены' : 'Комплектующая добавлена')
      onSaved()
    } catch (err) { setError(err instanceof Error ? err.message : 'Ошибка сохранения'); setSaving(false) }
  }

  return (
    <Modal title={item ? 'Редактирование' : 'Новый товар'} onClose={onClose}>
      <form className="stack" onSubmit={submit} noValidate>
        <div className="form-2">
          <div className="field"><label htmlFor="c-cat">Категория</label>
            <select id="c-cat" className="select" value={f.category_id} onChange={set('category_id')}>
              {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select></div>
          <div className="field"><label htmlFor="c-brand">Бренд</label><input id="c-brand" className="input" value={f.brand} onChange={set('brand')} /></div>
        </div>
        <div className="field"><label htmlFor="c-name">Название</label><input id="c-name" className="input" value={f.name} onChange={set('name')} /></div>
        <div className="form-2">
          <div className="field"><label htmlFor="c-sku">Артикул</label><input id="c-sku" className="input" value={f.sku} onChange={set('sku')} /></div>
          <div className="field"><label htmlFor="c-price">Цена, ₽</label><input id="c-price" className="input" inputMode="decimal" value={f.price} onChange={set('price')} /></div>
        </div>
        <div className="form-2">
          <div className="field"><label htmlFor="c-cost">Себестоимость, ₽</label><input id="c-cost" className="input" inputMode="decimal" value={f.cost} onChange={set('cost')} /></div>
          <div className="field"><label htmlFor="c-low">Порог остатка, шт.</label><input id="c-low" type="number" min="0" className="input" value={f.threshold} onChange={set('threshold')} /></div>
        </div>
        {!item && <div className="field"><label htmlFor="c-stock">Начальный остаток, шт.</label><input id="c-stock" className="input" inputMode="numeric" value={f.stock} onChange={set('stock')} /></div>}
        <div className="field"><label htmlFor="c-desc">Описание</label><textarea id="c-desc" className="textarea" value={f.description} onChange={set('description')} /></div>
        <div className="field"><label htmlFor="c-img">Ссылка на изображение</label><input id="c-img" className="input" placeholder="https://…" value={f.image_url} onChange={set('image_url')} /></div>

        <div className="field">
          <span className="label">Характеристики (для конфигуратора: socket, memory_type, tdp, …)</span>
          <div className="spec-edit">
            {rows.map((r, i) => (
              <div key={i} className="spec-edit-row">
                <input className="input" placeholder="ключ" aria-label="Ключ" value={r.key} onChange={e => setRows(rows.map((x, j) => j === i ? { ...x, key: e.target.value } : x))} />
                <input className="input" placeholder="значение" aria-label="Значение" value={r.value} onChange={e => setRows(rows.map((x, j) => j === i ? { ...x, value: e.target.value } : x))} />
                <button type="button" className="btn btn-ghost btn-icon" aria-label="Убрать" onClick={() => setRows(rows.filter((_, j) => j !== i))}><Icon name="x" size={16} /></button>
              </div>
            ))}
            <button type="button" className="btn btn-sm" style={{ alignSelf: 'flex-start' }} onClick={() => setRows([...rows, { key: '', value: '' }])}><Icon name="plus" size={15} /> Добавить</button>
          </div>
        </div>

        <label className="checkbox"><input type="checkbox" checked={f.is_active} onChange={set('is_active')} /> Показывать в каталоге</label>
        {error && <div className="notice notice-error"><Icon name="alert" size={18} /> {error}</div>}
        <div className="modal-actions" style={{ marginTop: 6 }}>
          <button type="button" className="btn" onClick={onClose}>Отмена</button>
          <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? 'Сохраняем…' : 'Сохранить'}</button>
        </div>
      </form>
    </Modal>
  )
}

/* ---------- остаток ---------- */

function StockCell({ c, onChanged }: { c: Component; onChanged: () => void }) {
  const toast = useToast()
  const [value, setValue] = useState(String(c.stock_quantity))
  const [busy, setBusy] = useState(false)

  const run = async (fn: () => Promise<unknown>) => {
    setBusy(true)
    try { await fn(); onChanged() } catch (e) { toast(e instanceof Error ? e.message : 'Ошибка', 'error'); setValue(String(c.stock_quantity)) } finally { setBusy(false) }
  }
  const commit = () => {
    const n = Number(value)
    if (value.trim() !== '' && Number.isInteger(n) && n >= 0 && n !== c.stock_quantity) run(() => api.admin.setStock(c.id, n))
    else setValue(String(c.stock_quantity))
  }

  return (
    <div className="stock-edit">
      <button className="btn btn-icon btn-sm" disabled={busy || c.stock_quantity <= 0} aria-label="Списать 1" onClick={() => run(() => api.admin.adjustStock(c.id, -1))}><Icon name="minus" size={14} /></button>
      <input className="input" inputMode="numeric" aria-label="Остаток" value={value} disabled={busy}
        onChange={e => setValue(e.target.value.replace(/\D/g, ''))} onBlur={commit} onKeyDown={e => e.key === 'Enter' && (e.target as HTMLInputElement).blur()} />
      <button className="btn btn-icon btn-sm" disabled={busy} aria-label="Добавить 1" onClick={() => run(() => api.admin.adjustStock(c.id, 1))}><Icon name="plus" size={14} /></button>
    </div>
  )
}

/* ---------- страница ---------- */

export default function AdminComponents() {
  const toast = useToast()
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('')
  const [active, setActive] = useState('')
  const [page, setPage] = useState(1)
  const [editing, setEditing] = useState<Component | 'new' | null>(null)
  const dSearch = useDebounced(search)

  const cats = useFetch(() => api.admin.categories(), [])
  const { data, loading, error, reload } = useFetch(() => api.admin.components({
    search: dSearch || undefined, category: category || undefined,
    is_active: active === '' ? undefined : active === 'true', page, size: 15,
  }), [dSearch, category, active, page])

  const act = async (fn: () => Promise<unknown>, ok: string) => {
    try { await fn(); toast(ok); reload() } catch (e) { toast(e instanceof Error ? e.message : 'Ошибка', 'error') }
  }

  return (
    <>
      <PageHead title="Склад" text="Каталог товаров, цены и остатки. Скрытые товары не видны покупателям."
        actions={<button className="btn btn-primary" disabled={!cats.data} onClick={() => setEditing('new')}><Icon name="plus" size={18} /> Добавить</button>} />

      <div className="toolbar">
        <div className="input-icon"><Icon name="search" size={17} />
          <input className="input" placeholder="Название, бренд или артикул" value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} /></div>
        <select className="select" aria-label="Категория" value={category} onChange={e => { setCategory(e.target.value); setPage(1) }}>
          <option value="">Все категории</option>
          {cats.data?.map(c => <option key={c.id} value={c.slug}>{c.name}</option>)}
        </select>
        <select className="select" aria-label="Видимость" value={active} onChange={e => { setActive(e.target.value); setPage(1) }}>
          <option value="">Все</option><option value="true">Активные</option><option value="false">Скрытые</option>
        </select>
      </div>

      {error ? <ErrorState message={error} onRetry={reload} /> : loading && !data ? <Spinner /> :
        data && data.items.length === 0 ? <EmptyState icon="cpu" title="Ничего не найдено" /> : (
          <div className={loading ? 'is-loading' : ''}>
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>Товар</th><th>Категория</th><th className="text-right">Цена</th><th>Остаток</th><th>Статус</th><th /></tr></thead>
                <tbody>
                  {data?.items.map(c => (
                    <tr key={c.id}>
                      <td><div className="cell-title">{c.name}</div><div className="cell-sub">{c.brand} · {c.sku}</div></td>
                      <td>{c.category?.name}</td>
                      <td className="text-right mono">{formatPrice(c.price)}</td>
                      <td><StockCell key={`${c.id}-${c.stock_quantity}`} c={c} onChanged={reload} /></td>
                      <td>{c.is_active ? <span className="badge badge-success">Активен</span> : <span className="badge">Скрыт</span>}</td>
                      <td>
                        <div className="row-actions">
                          <button className="btn btn-ghost btn-icon btn-sm" aria-label="Редактировать" onClick={() => setEditing(c)}><Icon name="edit" size={16} /></button>
                          <button className="btn btn-ghost btn-sm" onClick={() => act(() => api.admin.updateComponent(c.id, { is_active: !c.is_active }), c.is_active ? 'Товар скрыт' : 'Товар показан')}>{c.is_active ? 'Скрыть' : 'Показать'}</button>
                          <button className="btn btn-ghost btn-icon btn-sm" aria-label="Удалить" onClick={() => confirm(`Удалить «${c.name}»?`) && act(() => api.admin.deleteComponent(c.id), 'Товар удалён')}><Icon name="trash" size={16} /></button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={data?.page ?? 1} pages={data?.pages ?? 1} onChange={setPage} />
          </div>
        )}

      {editing && cats.data && (
        <ComponentForm item={editing === 'new' ? null : editing} categories={cats.data}
          onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload() }} />
      )}
    </>
  )
}
