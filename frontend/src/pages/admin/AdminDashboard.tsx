import { Link } from 'react-router-dom'
import { api } from '../../api'
import { Icon, type IconName } from '../../components/Icon'
import { StatusBadge } from '../../components/OrderView'
import { ErrorState, PageHead, Spinner } from '../../components/ui'
import { useFetch } from '../../hooks/useFetch'
import { formatDateTime, formatPrice } from '../../lib/format'

function Stat({ icon, label, value }: { icon: IconName; label: string; value: string | number }) {
  return (
    <div className="card stat">
      <div className="stat-label"><span className="stat-icon"><Icon name={icon} size={18} /></span>{label}</div>
      <div className="stat-value mono">{value}</div>
    </div>
  )
}

export default function AdminDashboard() {
  const stats = useFetch(api.admin.summary, [])
  const orders = useFetch(() => api.admin.orders({ size: 100 }), [])
  const low = useFetch(() => api.admin.components({ low_stock: true, is_active: true, size: 8 }), [])

  if (orders.error) return <ErrorState message={orders.error} onRetry={orders.reload} />
  if (stats.error) return <ErrorState message={stats.error} onRetry={stats.reload} />
  if (low.error) return <ErrorState message={low.error} onRetry={low.reload} />
  if (!stats.data || !orders.data || !low.data) return <Spinner />

  const all = orders.data.items
  const active = all.filter(o => o.status !== 'cancelled')
  const { revenue } = stats.data

  return (
    <>
      <PageHead title="Обзор" text="Что требует внимания прямо сейчас." />
      <div className="stats">
        <Stat icon="bolt" label="Новые заказы" value={stats.data.new} />
        <Stat icon="wrench" label="В работе" value={stats.data.in_progress} />
        <Stat icon="package" label="Всего заказов" value={stats.data.total} />
        <Stat icon="cart" label="Выручка (выполненные)" value={formatPrice(revenue)} />
      </div>

      <div className="two-col">
        <section className="card">
          <div className="row-between" style={{ marginBottom: 14 }}>
            <h3>Последние заказы</h3>
            <Link to="/admin/orders" className="btn btn-ghost btn-sm">Все</Link>
          </div>
          {active.length === 0 ? <p className="muted">Заказов пока нет.</p> : (
            <ul className="stack" style={{ gap: 0 }}>
              {active.slice(0, 6).map(o => (
                <li key={o.id} className="part">
                  <div className="grow">
                    <Link to={`/admin/orders/${o.id}`} className="part-name">Заказ №{o.id}</Link>
                    <div className="cell-sub">{o.contact_name} · {formatDateTime(o.created_at)}</div>
                  </div>
                  <StatusBadge status={o.status} />
                  <strong className="mono">{formatPrice(o.total_price)}</strong>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card">
          <div className="row-between" style={{ marginBottom: 14 }}>
            <h3>Заканчивается на складе</h3>
            <Link to="/admin/components" className="btn btn-ghost btn-sm">Склад</Link>
          </div>
          {low.data.items.length === 0 ? <p className="muted">Все позиции в достаточном количестве.</p> : (
            <ul className="stack" style={{ gap: 0 }}>
              {low.data.items.map(c => (
                <li key={c.id} className="part">
                  <div className="grow"><div className="part-name">{c.name}</div><div className="cell-sub">{c.category?.name}</div></div>
                  <span className={`badge ${c.stock_quantity === 0 ? 'badge-danger' : 'badge-warning'}`}>{c.stock_quantity} шт.</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  )
}
