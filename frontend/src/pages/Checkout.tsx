import { useEffect, useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { Icon } from '../components/Icon'
import { useToast } from '../components/Toast'
import { PageHead, Spinner } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { useCart } from '../hooks/useCart'
import { formatPrice } from '../lib/format'
import '../styles/builds.css'
import '../styles/cart.css'

interface Form { contact_name: string; contact_phone: string; delivery_address: string; comment: string }
type Errors = Partial<Record<keyof Form, string>>

function validate(f: Form): Errors {
  const e: Errors = {}
  if (f.contact_name.trim().length < 2) e.contact_name = 'Укажите имя'
  if (f.contact_phone.replace(/\D/g, '').length < 10) e.contact_phone = 'Введите телефон полностью, например +7 900 123-45-67'
  if (f.delivery_address.trim().length < 6) e.delivery_address = 'Укажите адрес: город, улица, дом'
  return e
}

export default function Checkout() {
  const { rows, total, count, loading, clear } = useCart()
  const { user } = useAuth()
  const navigate = useNavigate()
  const toast = useToast()
  const [form, setForm] = useState<Form>({ contact_name: user?.full_name ?? '', contact_phone: user?.phone ?? '', delivery_address: '', comment: '' })
  const [errors, setErrors] = useState<Errors>({})
  const [submitting, setSubmitting] = useState(false)
  const [serverError, setServerError] = useState<string | null>(null)

  // профиль подгружается асинхронно — подставляем контакты, когда он появился, не затирая введённое
  useEffect(() => {
    if (!user) return
    setForm(f => ({ ...f, contact_name: f.contact_name || (user.full_name ?? ''), contact_phone: f.contact_phone || (user.phone ?? '') }))
  }, [user])

  if (loading && rows.length === 0) return <div className="container page"><Spinner /></div>
  if (rows.length === 0 && !submitting) return <Navigate to="/cart" replace />

  const set = (k: keyof Form) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    setForm(f => ({ ...f, [k]: e.target.value }))
    if (errors[k]) setErrors(prev => ({ ...prev, [k]: undefined }))
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    const errs = validate(form)
    setErrors(errs)
    if (Object.keys(errs).length) return
    setSubmitting(true)
    setServerError(null)
    try {
      const order = await api.createOrder({
        ...form,
        comment: form.comment.trim() || undefined,
        // авторизованный пользователь оформляет заказ из серверной корзины, гость передаёт состав явно
        items: user ? undefined : rows.map(r => r.type === 'build'
          ? { build_id: r.build!.id, quantity: r.quantity }
          : { component_id: r.component!.id, quantity: r.quantity }),
      })
      await clear()
      toast('Заказ оформлен')
      navigate(`/orders/${order.id}?created=1`, { replace: true })
    } catch (err) {
      setServerError(err instanceof Error ? err.message : 'Не удалось оформить заказ')
      setSubmitting(false)
    }
  }

  return (
    <div className="container page">
      <PageHead crumbs={[{ to: '/', label: 'Главная' }, { to: '/cart', label: 'Корзина' }, { label: 'Оформление' }]} title="Оформление заказа" />

      <form className="build-layout" onSubmit={submit} noValidate>
        <div className="card stack">
          <h2 className="block-title">Контакты и доставка</h2>
          <div className="form-grid">
            <div className="field">
              <label htmlFor="name">Имя и фамилия</label>
              <input id="name" className="input" autoComplete="name" value={form.contact_name} onChange={set('contact_name')} aria-invalid={!!errors.contact_name} />
              {errors.contact_name && <span className="field-error">{errors.contact_name}</span>}
            </div>
            <div className="field">
              <label htmlFor="phone">Телефон</label>
              <input id="phone" className="input" type="tel" autoComplete="tel" placeholder="+7 900 123-45-67" value={form.contact_phone} onChange={set('contact_phone')} aria-invalid={!!errors.contact_phone} />
              {errors.contact_phone && <span className="field-error">{errors.contact_phone}</span>}
            </div>
          </div>
          <div className="field">
            <label htmlFor="address">Адрес доставки</label>
            <input id="address" className="input" autoComplete="street-address" placeholder="Город, улица, дом, квартира" value={form.delivery_address} onChange={set('delivery_address')} aria-invalid={!!errors.delivery_address} />
            {errors.delivery_address && <span className="field-error">{errors.delivery_address}</span>}
          </div>
          <div className="field">
            <label htmlFor="comment">Комментарий к заказу <span className="muted">(необязательно)</span></label>
            <textarea id="comment" className="textarea" value={form.comment} onChange={set('comment')} placeholder="Удобное время звонка, пожелания по сборке" />
          </div>
          <p className="muted note"><Icon name="info" size={16} /> Оплата при получении или по счёту — менеджер свяжется с вами для подтверждения заказа.</p>
        </div>

        <aside className="card summary">
          <h3>Состав заказа</h3>
          <ul className="mini-list">
            {rows.map(r => (
              <li key={r.key}><span className="grow">{r.title} <span className="muted">× {r.quantity}</span></span><span className="mono">{formatPrice(r.lineTotal)}</span></li>
            ))}
          </ul>
          <div className="row-between total-line">
            <span>Итого ({count})</span>
            <strong className="product-price mono">{formatPrice(total)}</strong>
          </div>
          {serverError && <div className="notice notice-error"><Icon name="alert" size={18} /> {serverError}</div>}
          <button type="submit" className="btn btn-primary btn-lg btn-block" disabled={submitting}>
            {submitting ? 'Оформляем…' : 'Подтвердить заказ'}
          </button>
          <Link to="/cart" className="btn btn-ghost btn-block">Вернуться в корзину</Link>
        </aside>
      </form>
    </div>
  )
}
