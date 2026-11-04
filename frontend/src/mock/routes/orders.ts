import { ApiError } from '../../api/errors'
import type { Order, OrderItem, OrderLineInput } from '../../api/types'
import { optionalUser, requireUser } from '../auth'
import { db, findComponent, nextId, save, serializeBuild } from '../db'
import { paginate, route } from '../router'
import { cartOf } from './cart'

export function restock(order: Order) {
  for (const item of order.items) {
    if (item.composition) {
      for (const part of item.composition) { const c = findComponent(part.component_id); if (c) c.stock_quantity += part.quantity * item.quantity }
    } else if (item.component_id) {
      const c = findComponent(item.component_id); if (c) c.stock_quantity += item.quantity
    }
  }
}

route('POST', '/orders', ({ token, body }) => {
  const user = optionalUser(token)
  // авторизованный пользователь оформляет заказ из серверной корзины; гость — из переданных items
  const lines: OrderLineInput[] = user
    ? cartOf(user.id).items.map(i => ({ component_id: i.component_id ?? undefined, build_id: i.build_id ?? undefined, quantity: i.quantity }))
    : body?.items ?? []
  if (!lines.length) throw new ApiError(400, 'Корзина пуста', 'business_rule_violation')
  for (const f of ['contact_name', 'contact_phone', 'delivery_address']) {
    if (!String(body?.[f] ?? '').trim()) throw new ApiError(422, 'Заполните контактные данные и адрес доставки', 'validation_error')
  }

  const need = new Map<number, number>()
  const addNeed = (id: number, qty: number) => need.set(id, (need.get(id) ?? 0) + qty)
  const items: Omit<OrderItem, 'id'>[] = []

  for (const line of lines) {
    const qty = Math.max(1, line.quantity || 1)
    if (line.component_id) {
      const c = findComponent(line.component_id)
      if (!c || !c.is_active) throw new ApiError(404, 'Товар из корзины больше недоступен', 'not_found')
      addNeed(c.id, qty)
      items.push({ component_id: c.id, build_id: null, title: c.name, unit_price: c.price, quantity: qty, composition: null })
    } else if (line.build_id) {
      const rec = db.builds.find(b => b.id === line.build_id)
      if (!rec) throw new ApiError(404, 'Сборка из корзины больше недоступна', 'not_found')
      const build = serializeBuild(rec)
      build.items.forEach(i => addNeed(i.component.id, i.quantity * qty))
      items.push({
        component_id: null, build_id: build.id, title: build.name, unit_price: build.price, quantity: qty,
        composition: build.items.map(i => ({ component_id: i.component.id, name: i.component.name, unit_price: i.component.price, quantity: i.quantity })),
      })
    }
  }

  for (const [id, qty] of need) {
    const c = findComponent(id)!
    if (c.stock_quantity < qty) {
      throw new ApiError(409, `Недостаточно на складе: «${c.name}» (в наличии ${c.stock_quantity})`, 'insufficient_stock')
    }
  }
  for (const [id, qty] of need) findComponent(id)!.stock_quantity -= qty

  const now = new Date().toISOString()
  const order: Order = {
    id: nextId('order'),
    user_id: user?.id ?? null,
    status: 'new',
    total_price: items.reduce((s, i) => s + Number(i.unit_price) * i.quantity, 0).toFixed(2),
    contact_name: String(body.contact_name).trim(),
    contact_phone: String(body.contact_phone).trim(),
    delivery_address: String(body.delivery_address).trim(),
    comment: body.comment ? String(body.comment).trim() : null,
    admin_comment: null,
    created_at: now,
    items: items.map((i, n) => ({ ...i, id: n + 1 })),
    status_history: [{ id: 1, from_status: null, to_status: 'new', comment: null, created_at: now, changed_by_id: user?.id ?? null }],
  }
  db.orders.push(order)
  if (user) cartOf(user.id).items = []
  save()
  return order
})

route('GET', '/orders', ({ token, query }) => {
  const user = requireUser(token)
  const list = db.orders.filter(o => o.user_id === user.id).sort((a, b) => b.id - a.id)
  return paginate(list, query, 10)
})

/** Заказ с пользователем видит только владелец; гостевые заказы (до авторизации) открываются по номеру. */
function findVisible(id: string, token: string | null): Order {
  const order = db.orders.find(o => o.id === Number(id))
  if (!order) throw new ApiError(404, 'Заказ не найден', 'not_found')
  if (order.user_id !== null && order.user_id !== requireUser(token).id) throw new ApiError(404, 'Заказ не найден', 'not_found')
  return order
}

route('GET', '/orders/:id', ({ params, token }) => findVisible(params.id, token))

route('POST', '/orders/:id/cancel', ({ params, token }) => {
  const user = requireUser(token)
  const order = findVisible(params.id, token)
  if (order.user_id !== user.id) throw new ApiError(404, 'Заказ не найден', 'not_found')
  if (!['new', 'confirmed'].includes(order.status)) {
    throw new ApiError(409, 'Отменить можно только новый или подтверждённый заказ', 'conflict')
  }
  restock(order)
  order.status_history.push({
    id: order.status_history.length + 1, from_status: order.status, to_status: 'cancelled',
    comment: 'Отменён покупателем', created_at: new Date().toISOString(), changed_by_id: user.id,
  })
  order.status = 'cancelled'
  save()
  return order
})
