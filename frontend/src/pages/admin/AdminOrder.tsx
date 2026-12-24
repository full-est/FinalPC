import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../../api'
import type { Order, OrderStatus } from '../../api/types'
import { OrderView } from '../../components/OrderView'
import { useToast } from '../../components/Toast'
import { ErrorState, PageHead, Spinner } from '../../components/ui'
import { useFetch } from '../../hooks/useFetch'
import { formatDateTime } from '../../lib/format'
import { NEXT_STATUS, STATUS_LABEL } from '../../lib/status'

export default function AdminOrder() {
  const id = Number(useParams().id)
  const toast = useToast()
  const { data, loading, error, reload } = useFetch(() => api.admin.order(id), [id])
  const [order, setOrder] = useState<Order | null>(null)
  const [statusComment, setStatusComment] = useState('')
  const [adminComment, setAdminComment] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => { if (data) { setOrder(data); setAdminComment(data.admin_comment ?? '') } }, [data])

  if (loading) return <Spinner />
  if (error || !order) return <ErrorState message={error ?? 'Заказ не найден'} onRetry={reload} />

  const run = async (fn: () => Promise<Order>, ok: string) => {
    setBusy(true)
    try { setOrder(await fn()); toast(ok) } catch (e) { toast(e instanceof Error ? e.message : 'Ошибка', 'error') } finally { setBusy(false) }
  }

  const changeStatus = (s: OrderStatus) => {
    if (s === 'cancelled' && !confirm('Отменить заказ? Товары вернутся на склад.')) return
    run(() => api.admin.setOrderStatus(order.id, s, statusComment.trim() || undefined), `Статус: ${STATUS_LABEL[s]}`)
      .then(() => setStatusComment(''))
  }

  const next = order.allowed_statuses ?? NEXT_STATUS[order.status]

  return (
    <>
      <PageHead
        crumbs={[{ to: '/admin/orders', label: 'Заказы' }, { label: `№${order.id}` }]}
        title={`Заказ №${order.id}`}
        text={`Оформлен ${formatDateTime(order.created_at)}`}
      />

      <div className="card stack" style={{ marginBottom: 24 }}>
        <h3>Управление заказом</h3>
        {next.length === 0 ? (
          <p className="muted">Заказ завершён — статус изменить нельзя.</p>
        ) : (
          <>
            <div className="field">
              <label htmlFor="sc">Комментарий к смене статуса (попадёт в историю)</label>
              <input id="sc" className="input" value={statusComment} onChange={e => setStatusComment(e.target.value)} placeholder="Например: подтвердили по телефону" />
            </div>
            <div className="status-actions">
              {next.map(s => (
                <button key={s} disabled={busy} className={`btn ${s === 'cancelled' ? 'btn-danger' : 'btn-primary'}`} onClick={() => changeStatus(s)}>
                  {s === 'cancelled' ? 'Отменить заказ' : `Перевести: ${STATUS_LABEL[s]}`}
                </button>
              ))}
            </div>
          </>
        )}
        <div className="field">
          <label htmlFor="ac">Сообщение для покупателя (трек-номер, детали доставки)</label>
          <div className="row">
            <input id="ac" className="input" value={adminComment} onChange={e => setAdminComment(e.target.value)} />
            <button className="btn" disabled={busy || adminComment === (order.admin_comment ?? '')}
              onClick={() => run(() => api.admin.setOrderComment(order.id, adminComment.trim()), 'Комментарий сохранён')}>Сохранить</button>
          </div>
        </div>
      </div>

      <OrderView order={order} admin />
    </>
  )
}
