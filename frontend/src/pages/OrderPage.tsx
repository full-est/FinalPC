import { Link, useParams, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { Icon } from '../components/Icon'
import { OrderView } from '../components/OrderView'
import { ErrorState, PageHead, Spinner } from '../components/ui'
import { useFetch } from '../hooks/useFetch'
import { formatDateTime } from '../lib/format'
import '../styles/builds.css'
import '../styles/cart.css'

export default function OrderPage() {
  const id = Number(useParams().id)
  const created = useSearchParams()[0].get('created') === '1'
  const { data: order, loading, error, reload } = useFetch(() => api.order(id), [id])

  if (loading) return <div className="container page"><Spinner /></div>
  if (error || !order) return <div className="container page"><ErrorState message={error ?? 'Заказ не найден'} onRetry={reload} /></div>

  return (
    <div className="container page">
      {created && (
        <div className="card success-banner">
          <div className="success-icon"><Icon name="check" size={30} /></div>
          <div>
            <h2>Спасибо! Заказ №{order.id} оформлен</h2>
            <p className="muted">Менеджер свяжется с вами по телефону {order.contact_phone} для подтверждения.</p>
          </div>
          <Link to="/builds" className="btn">Продолжить покупки</Link>
        </div>
      )}
      <PageHead
        crumbs={[{ to: '/', label: 'Главная' }, { label: `Заказ №${order.id}` }]}
        title={`Заказ №${order.id}`}
        text={`Оформлен ${formatDateTime(order.created_at)}`}
      />
      <OrderView order={order} />
    </div>
  )
}
