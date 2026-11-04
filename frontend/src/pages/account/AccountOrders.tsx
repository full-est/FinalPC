import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api'
import { StatusBadge } from '../../components/OrderView'
import { Pagination } from '../../components/Pagination'
import { EmptyState, ErrorState, PageHead, Spinner } from '../../components/ui'
import { useFetch } from '../../hooks/useFetch'
import { formatDateTime, formatPrice } from '../../lib/format'

export default function AccountOrders() {
  const [page, setPage] = useState(1)
  const { data, loading, error, reload } = useFetch(() => api.orders({ page, size: 8 }), [page])

  return (
    <>
      <PageHead title="Мои заказы" text="История покупок и текущий статус каждого заказа." />
      {error ? <ErrorState message={error} onRetry={reload} /> : loading && !data ? <Spinner /> :
        data && data.items.length === 0 ? (
          <EmptyState icon="package" title="Заказов пока нет" text="Оформите первый заказ — он появится здесь."
            action={<Link to="/builds" className="btn btn-primary">Выбрать компьютер</Link>} />
        ) : (
          <div className={loading ? 'is-loading' : ''}>
            <ul className="stack">
              {data?.items.map(o => (
                <li key={o.id}>
                  <Link to={`/orders/${o.id}`} className="card card-hover order-row">
                    <div className="grow">
                      <strong>Заказ №{o.id}</strong>
                      <div className="muted cell-sub">{formatDateTime(o.created_at)} · {o.items.map(i => i.title).join(', ')}</div>
                    </div>
                    <StatusBadge status={o.status} />
                    <strong className="mono">{formatPrice(o.total_price)}</strong>
                  </Link>
                </li>
              ))}
            </ul>
            <Pagination page={data?.page ?? 1} pages={data?.pages ?? 1} onChange={setPage} />
          </div>
        )}
    </>
  )
}
