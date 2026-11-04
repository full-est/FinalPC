import { useState } from 'react'
import { api } from '../../api'
import { Icon } from '../../components/Icon'
import { useToast } from '../../components/Toast'
import { ErrorState, PageHead, Spinner } from '../../components/ui'
import { useFetch } from '../../hooks/useFetch'

export default function AdminCategories() {
  const toast = useToast()
  const { data, error, reload } = useFetch(() => api.admin.categories(), [])
  const [slug, setSlug] = useState('')
  const [name, setName] = useState('')
  const [editId, setEditId] = useState<number | null>(null)
  const [editName, setEditName] = useState('')

  const act = async (fn: () => Promise<unknown>, ok: string) => {
    try { await fn(); toast(ok); reload(); return true } catch (e) { toast(e instanceof Error ? e.message : 'Ошибка', 'error'); return false }
  }

  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return <Spinner />

  return (
    <>
      <PageHead title="Категории" text="Категорию с товарами удалить нельзя. Slug используется конфигуратором и фильтрами." />

      <form className="toolbar" onSubmit={async e => {
        e.preventDefault()
        if (await act(() => api.admin.createCategory({ slug: slug.trim(), name: name.trim() }), 'Категория добавлена')) { setSlug(''); setName('') }
      }}>
        <input className="input" style={{ flex: 1 }} placeholder="Название (например, Мониторы)" aria-label="Название" value={name} onChange={e => setName(e.target.value)} />
        <input className="input" style={{ flex: 1 }} placeholder="slug (monitor)" aria-label="Slug" value={slug} onChange={e => setSlug(e.target.value)} />
        <button className="btn btn-primary" disabled={!slug.trim() || !name.trim()}><Icon name="plus" size={18} /> Добавить</button>
      </form>

      <div className="table-wrap">
        <table className="table">
          <thead><tr><th>Название</th><th>Slug</th><th /></tr></thead>
          <tbody>
            {data.map(c => (
              <tr key={c.id}>
                <td>{editId === c.id
                  ? <input className="input" autoFocus value={editName} onChange={e => setEditName(e.target.value)} />
                  : <span className="cell-title">{c.name}</span>}</td>
                <td className="muted">{c.slug}</td>
                <td>
                  <div className="row-actions">
                    {editId === c.id ? (
                      <>
                        <button className="btn btn-sm btn-primary" onClick={async () => { if (await act(() => api.admin.updateCategory(c.id, { name: editName.trim() }), 'Сохранено')) setEditId(null) }}>Сохранить</button>
                        <button className="btn btn-sm" onClick={() => setEditId(null)}>Отмена</button>
                      </>
                    ) : (
                      <>
                        <button className="btn btn-ghost btn-icon btn-sm" aria-label="Переименовать" onClick={() => { setEditId(c.id); setEditName(c.name) }}><Icon name="edit" size={16} /></button>
                        <button className="btn btn-ghost btn-icon btn-sm" aria-label="Удалить" onClick={() => confirm(`Удалить категорию «${c.name}»?`) && act(() => api.admin.deleteCategory(c.id), 'Категория удалена')}><Icon name="trash" size={16} /></button>
                      </>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
