import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../../api'
import type { OrderStatus } from '../../api/types'
import { Icon } from '../../components/Icon'
import { StatusBadge } from '../../components/OrderView'
import { Pagination } from '../../components/Pagination'
import { EmptyState, ErrorState, PageHead, Spinner } from '../../components/ui'
import { useDebounced, useFetch } from '../../hooks/useFetch'
import { formatDateTime, formatPrice } from '../../lib/format'
import { ALL_STATUSES, STATUS_LABEL } from '../../lib/status'

export default function AdminOrders() {
  const navigate = useNavigate()
  const [status, setStatus] = useState<OrderStatus | ''>('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const dSearch = useDebounced(search)
  const { data, loading, error, reload } = useFetch(
    () => api.admin.orders({ status: status || undefined, search: dSearch || undefined, page, size: 10 }), [status, dSearch, page])

  return (
    <>
      <PageHead title="Заказы" text="Все заказы покупателей. Откройте заказ, чтобы сменить статус или оставить комментарий." />

      <div className="tabs">
        <button className={`chip ${!status ? 'chip-active' : ''}`} onClick={() => { setStatus(''); setPage(1) }}>Все</button>
        {ALL_STATUSES.map(s => (
          <button key={s} className={`chip ${status === s ? 'chip-active' : ''}`} onClick={() => { setStatus(s); setPage(1) }}>{STATUS_LABEL[s]}</button>
        ))}
      </div>
      <div className="toolbar">
        <div className="input-icon">
          <Icon name="search" size={17} />
          <input className="input" placeholder="Номер, имя или телефон" value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} />
        </div>
      </div>

      {error ? <ErrorState message={error} onRetry={reload} /> : loading && !data ? <Spinner /> :
        data && data.items.length === 0 ? <EmptyState icon="package" title="Заказов не найдено" text="Измените фильтры или дождитесь новых заказов." /> : (
          <div className={loading ? 'is-loading' : ''}>
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>№</th><th>Дата</th><th>Покупатель</th><th>Статус</th><th className="text-right">Сумма</th></tr></thead>
                <tbody>
                  {data?.items.map(o => (
                    <tr key={o.id} className="clickable" onClick={() => navigate(`/admin/orders/${o.id}`)}>
                      <td><strong>#{o.id}</strong></td>
                      <td>{formatDateTime(o.created_at)}</td>
                      <td><div className="cell-title">{o.contact_name}</div><div className="cell-sub">{o.contact_phone}</div></td>
                      <td><StatusBadge status={o.status} /></td>
                      <td className="text-right mono"><strong>{formatPrice(o.total_price)}</strong></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={data?.page ?? 1} pages={data?.pages ?? 1} onChange={setPage} />
          </div>
        )}
    </>
  )
}
