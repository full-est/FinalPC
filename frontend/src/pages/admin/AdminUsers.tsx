import { useState } from 'react'
import { api } from '../../api'
import type { User, UserRole } from '../../api/types'
import { Icon } from '../../components/Icon'
import { Pagination } from '../../components/Pagination'
import { useToast } from '../../components/Toast'
import { EmptyState, ErrorState, PageHead, Spinner } from '../../components/ui'
import { useAuth } from '../../hooks/useAuth'
import { useDebounced, useFetch } from '../../hooks/useFetch'
import { formatDate } from '../../lib/format'

export default function AdminUsers() {
  const toast = useToast()
  const { user: me } = useAuth()
  const [search, setSearch] = useState('')
  const [role, setRole] = useState<UserRole | ''>('')
  const [page, setPage] = useState(1)
  const dSearch = useDebounced(search)
  const { data, loading, error, reload } = useFetch(
    () => api.admin.users({ search: dSearch || undefined, role: role || undefined, page, size: 15 }), [dSearch, role, page])

  const update = async (u: User, patch: { role?: UserRole; is_active?: boolean }, ok: string) => {
    try { await api.admin.updateUser(u.id, patch); toast(ok); reload() } catch (e) { toast(e instanceof Error ? e.message : 'Ошибка', 'error') }
  }

  return (
    <>
      <PageHead title="Пользователи" text="Назначайте администраторов и блокируйте аккаунты. Себя разжаловать или заблокировать нельзя." />
      <div className="toolbar">
        <div className="input-icon"><Icon name="search" size={17} />
          <input className="input" placeholder="Email или имя" value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} /></div>
        <select className="select" aria-label="Роль" value={role} onChange={e => { setRole(e.target.value as UserRole | ''); setPage(1) }}>
          <option value="">Все роли</option><option value="user">Покупатели</option><option value="admin">Администраторы</option>
        </select>
      </div>

      {error ? <ErrorState message={error} onRetry={reload} /> : loading && !data ? <Spinner /> :
        data && data.items.length === 0 ? <EmptyState icon="user" title="Пользователи не найдены" /> : (
          <div className={loading ? 'is-loading' : ''}>
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>Пользователь</th><th>Роль</th><th>Статус</th><th>Регистрация</th><th /></tr></thead>
                <tbody>
                  {data?.items.map(u => {
                    const self = u.id === me?.id
                    return (
                      <tr key={u.id}>
                        <td><div className="cell-title">{u.full_name || '—'} {self && <span className="badge badge-accent">Это вы</span>}</div><div className="cell-sub">{u.email}</div></td>
                        <td>{u.role === 'admin' ? <span className="badge badge-accent">Администратор</span> : <span className="badge">Покупатель</span>}</td>
                        <td>{u.is_active ? <span className="badge badge-success">Активен</span> : <span className="badge badge-danger">Заблокирован</span>}</td>
                        <td>{formatDate(u.created_at)}</td>
                        <td>
                          <div className="row-actions">
                            <button className="btn btn-ghost btn-sm" disabled={self && u.role === 'admin'}
                              onClick={() => update(u, { role: u.role === 'admin' ? 'user' : 'admin' }, u.role === 'admin' ? 'Права сняты' : 'Назначен администратором')}>
                              {u.role === 'admin' ? 'Снять права' : 'Сделать админом'}</button>
                            <button className="btn btn-ghost btn-sm" disabled={self}
                              onClick={() => update(u, { is_active: !u.is_active }, u.is_active ? 'Пользователь заблокирован' : 'Пользователь разблокирован')}>
                              {u.is_active ? 'Заблокировать' : 'Разблокировать'}</button>
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
            <Pagination page={data?.page ?? 1} pages={data?.pages ?? 1} onChange={setPage} />
          </div>
        )}
    </>
  )
}
