import { useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import type { Order } from '../api/types'
import { Icon } from '../components/Icon'
import { OrderView } from '../components/OrderView'
import { ErrorState, PageHead, Spinner } from '../components/ui'
import { useToast } from '../components/Toast'
import { useAuth } from '../hooks/useAuth'
import { useFetch } from '../hooks/useFetch'
import { formatDateTime } from '../lib/format'
import '../styles/builds.css'
import '../styles/cart.css'

export default function OrderPage() {
  const id = Number(useParams().id)
  const created = useSearchParams()[0].get('created') === '1'
  const { data, loading, error, reload } = useFetch(() => api.order(id), [id])
  const { user } = useAuth()
  const toast = useToast()
  const [order, setOrder] = useState<Order | null>(null)
  const [cancelling, setCancelling] = useState(false)
  const shown = order ?? data

  const cancel = async () => {
    if (!shown || !confirm('Отменить заказ? Товары вернутся на склад.')) return
    setCancelling(true)
    try { setOrder(await api.cancelOrder(shown.id)); toast('Заказ отменён') }
    catch (e) { toast(e instanceof Error ? e.message : 'Не удалось отменить заказ', 'error') }
    finally { setCancelling(false) }
  }

  if (loading) return <div className="container page"><Spinner /></div>
  if (error || !shown) return <div className="container page"><ErrorState message={error ?? 'Заказ не найден'} onRetry={reload} /></div>

  return (
    <div className="container page">
      {created && (
        <div className="card success-banner">
          <div className="success-icon"><Icon name="check" size={30} /></div>
          <div>
            <h2>Спасибо! Заказ №{shown.id} оформлен</h2>
            <p className="muted">Менеджер свяжется с вами по телефону {shown.contact_phone} для подтверждения.</p>
          </div>
          <Link to="/builds" className="btn">Продолжить покупки</Link>
        </div>
      )}
      <PageHead
        crumbs={[{ to: '/', label: 'Главная' }, { label: `Заказ №${shown.id}` }]}
        title={`Заказ №${shown.id}`}
        text={`Оформлен ${formatDateTime(shown.created_at)}`}
        actions={user && shown.user_id === user.id && ['new', 'confirmed'].includes(shown.status) &&
          <button className="btn btn-danger" disabled={cancelling} onClick={cancel}>Отменить заказ</button>}
      />
      <OrderView order={shown} />
    </div>
  )
}
