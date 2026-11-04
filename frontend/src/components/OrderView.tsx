import type { Order } from '../api/types'
import { formatDateTime, formatPrice } from '../lib/format'
import { STATUS_BADGE, STATUS_LABEL } from '../lib/status'
import { Icon } from './Icon'

export function StatusBadge({ status }: { status: Order['status'] }) {
  return <span className={`badge ${STATUS_BADGE[status]}`}>{STATUS_LABEL[status]}</span>
}

/** Карточка заказа: позиции, доставка и хронология статусов. Используется и покупателем, и в админке. */
export function OrderView({ order, admin = false }: { order: Order; admin?: boolean }) {
  return (
    <div className="order-grid">
      <section className="card">
        <h2 className="block-title">Состав заказа</h2>
        <ul className="order-items">
          {order.items.map(i => (
            <li key={i.id}>
              <div className="row-between">
                <div>
                  <strong>{i.title}</strong>
                  <div className="muted">{formatPrice(i.unit_price)} × {i.quantity}</div>
                </div>
                <strong className="mono">{formatPrice(Number(i.unit_price) * i.quantity)}</strong>
              </div>
              {i.composition && (
                <details className="cart-details">
                  <summary>Состав сборки</summary>
                  <ul>{i.composition.map(c => <li key={c.component_id}><span>{c.name}</span><span className="mono muted">{formatPrice(c.unit_price)}</span></li>)}</ul>
                </details>
              )}
            </li>
          ))}
        </ul>
        <div className="row-between total-line">
          <span>Итого</span>
          <strong className="product-price mono">{formatPrice(order.total_price)}</strong>
        </div>
      </section>

      <div className="stack">
        <section className="card stack" style={{ gap: 12 }}>
          <div className="row-between"><h3>Доставка</h3><StatusBadge status={order.status} /></div>
          <dl className="kv">
            <div><dt>Получатель</dt><dd>{order.contact_name}</dd></div>
            <div><dt>Телефон</dt><dd>{order.contact_phone}</dd></div>
            <div><dt>Адрес</dt><dd>{order.delivery_address}</dd></div>
            {order.comment && <div><dt>Комментарий покупателя</dt><dd>{order.comment}</dd></div>}
            {order.admin_comment && <div><dt>Сообщение магазина</dt><dd>{order.admin_comment}</dd></div>}
          </dl>
        </section>

        <section className="card">
          <h3 style={{ marginBottom: 16 }}>История статусов</h3>
          <ol className="timeline">
            {order.status_history.map(h => (
              <li key={h.id}>
                <span className="dot"><Icon name="check" size={12} /></span>
                <div>
                  <strong>{STATUS_LABEL[h.to_status]}</strong>
                  <div className="muted">{formatDateTime(h.created_at)}</div>
                  {h.comment && <div className="timeline-note">{h.comment}</div>}
                  {admin && h.changed_by_id != null && <div className="muted">Изменил: пользователь #{h.changed_by_id}</div>}
                </div>
              </li>
            ))}
          </ol>
        </section>
      </div>
    </div>
  )
}
