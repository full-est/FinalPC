import { useMemo, useState } from 'react'
import { allPages, api } from '../../api'
import type { Build, Category, Component } from '../../api/types'
import { Icon } from '../../components/Icon'
import { Modal } from '../../components/Modal'
import { useToast } from '../../components/Toast'
import { EmptyState, ErrorState, PageHead, Spinner } from '../../components/ui'
import { useFetch } from '../../hooks/useFetch'
import { partOf } from '../../lib/build'
import { formatPrice } from '../../lib/format'

function BuildForm({ build, categories, components, onClose, onSaved }: {
  build: Build | null; categories: Category[]; components: Component[]; onClose: () => void; onSaved: () => void
}) {
  const toast = useToast()
  const [name, setName] = useState(build?.name ?? '')
  const [description, setDescription] = useState(build?.description ?? '')
  const [salePrice, setSalePrice] = useState(build?.sale_price ?? '')
  const [published, setPublished] = useState(build?.is_published ?? false)
  const [picked, setPicked] = useState<Record<string, number | ''>>(
    () => Object.fromEntries(categories.map(c => [c.slug, (build && partOf(build, c.slug)?.id) || ''])))
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const byCategory = useMemo(() => {
    const m: Record<string, Component[]> = {}
    for (const c of components) (m[c.category?.slug ?? ''] ??= []).push(c)
    return m
  }, [components])

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!name.trim()) return setError('Укажите название сборки')
    const items = Object.entries(picked).flatMap(([slug, id]) => {
      if (id === '') return []
      const original = build?.items.filter(i => i.component.category?.slug === slug) ?? []
      if (original[0]?.component.id === id) {
        return original.map(i => ({ component_id: i.component.id, quantity: i.quantity }))
      }
      return [{ component_id: id, quantity: 1 }]
    })
    setSaving(true); setError(null)
    try {
      const data = { sale_price: salePrice.trim() || null, name: name.trim(), description: description.trim() || null, is_published: published, items }
      if (build) await api.admin.updateBuild(build.id, data); else await api.admin.createBuild(data)
      toast(build ? 'Сборка обновлена' : 'Сборка создана')
      onSaved()
    } catch (err) { setError(err instanceof Error ? err.message : 'Ошибка сохранения'); setSaving(false) }
  }

  return (
    <Modal title={build ? 'Редактирование сборки' : 'Новая сборка'} onClose={onClose}>
      <form className="stack" onSubmit={submit} noValidate>
        <div className="field"><label htmlFor="b-name">Название</label><input id="b-name" className="input" value={name} onChange={e => setName(e.target.value)} /></div>
        <div className="field"><label htmlFor="b-price">Цена ПК, ₽</label><input id="b-price" className="input" inputMode="decimal" placeholder="По сумме комплектующих" value={salePrice} onChange={e => setSalePrice(e.target.value)} /></div>
        <div className="field"><label htmlFor="b-desc">Описание</label><textarea id="b-desc" className="textarea" value={description} onChange={e => setDescription(e.target.value)} /></div>
        {categories.map(c => (
          <div key={c.id} className="field">
            <label htmlFor={`b-${c.slug}`}>{c.name}</label>
            <select id={`b-${c.slug}`} className="select" value={picked[c.slug]} onChange={e => setPicked({ ...picked, [c.slug]: e.target.value ? Number(e.target.value) : '' })}>
              <option value="">— не выбрано —</option>
              {(byCategory[c.slug] ?? []).map(x => <option key={x.id} value={x.id}>{x.name} — {formatPrice(x.price)}</option>)}
            </select>
          </div>
        ))}
        <label className="checkbox"><input type="checkbox" checked={published} onChange={e => setPublished(e.target.checked)} /> Опубликована (видна покупателям)</label>
        {error && <div className="notice notice-error"><Icon name="alert" size={18} /> {error}</div>}
        <div className="modal-actions" style={{ marginTop: 6 }}>
          <button type="button" className="btn" onClick={onClose}>Отмена</button>
          <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? 'Сохраняем…' : 'Сохранить'}</button>
        </div>
      </form>
    </Modal>
  )
}

export default function AdminBuilds() {
  const toast = useToast()
  const [editing, setEditing] = useState<Build | 'new' | null>(null)
  const builds = useFetch(() => allPages(page => api.admin.builds({ page, size: 100 })), [])
  const cats = useFetch(() => api.admin.categories(), [])
  const comps = useFetch(() => allPages(page => api.admin.components({ page, is_active: true, size: 100 })), [])

  const act = async (fn: () => Promise<unknown>, ok: string) => {
    try { await fn(); toast(ok); builds.reload() } catch (e) { toast(e instanceof Error ? e.message : 'Ошибка', 'error') }
  }

  if (builds.error) return <ErrorState message={builds.error} onRetry={builds.reload} />
  if (!builds.data || !cats.data || !comps.data) return <Spinner />

  return (
    <>
      <PageHead title="Готовые сборки" text="Состав проверяется правилами конфигуратора. Черновики не видны покупателям."
        actions={<button className="btn btn-primary" onClick={() => setEditing('new')}><Icon name="plus" size={18} /> Создать</button>} />

      {builds.data.items.length === 0 ? <EmptyState icon="box" title="Сборок пока нет" /> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>Сборка</th><th>Процессор / видеокарта</th><th className="text-right">Цена</th><th>Статус</th><th /></tr></thead>
            <tbody>
              {builds.data.items.map(b => (
                <tr key={b.id}>
                  <td><div className="cell-title">{b.name}</div><div className="cell-sub">{b.items.length} комплектующих</div></td>
                  <td className="cell-sub">{partOf(b, 'cpu')?.name ?? '—'}<br />{partOf(b, 'gpu')?.name ?? '—'}</td>
                  <td className="text-right mono">{formatPrice(b.price)}</td>
                  <td>{b.is_published ? <span className="badge badge-success">Опубликована</span> : <span className="badge">Черновик</span>}</td>
                  <td>
                    <div className="row-actions">
                      <button className="btn btn-ghost btn-sm" onClick={() => act(() => api.admin.updateBuild(b.id, { is_published: !b.is_published }), b.is_published ? 'Снята с публикации' : 'Опубликована')}>{b.is_published ? 'Скрыть' : 'Опубликовать'}</button>
                      <button className="btn btn-ghost btn-icon btn-sm" aria-label="Редактировать" onClick={() => setEditing(b)}><Icon name="edit" size={16} /></button>
                      <button className="btn btn-ghost btn-icon btn-sm" aria-label="Удалить" onClick={() => confirm(`Удалить сборку «${b.name}»?`) && act(() => api.admin.deleteBuild(b.id), 'Сборка удалена')}><Icon name="trash" size={16} /></button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {editing && (
        <BuildForm build={editing === 'new' ? null : editing} categories={cats.data} components={comps.data.items}
          onClose={() => setEditing(null)} onSaved={() => { setEditing(null); builds.reload() }} />
      )}
    </>
  )
}
