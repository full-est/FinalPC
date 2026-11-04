import { ApiError } from '../../api/errors'
import type { Order, OrderItem, OrderLineInput } from '../../api/types'
import { db, findComponent, nextId, save, serializeBuild } from '../db'
import { route } from '../router'

route('POST', '/orders', ({ body }) => {
  const lines: OrderLineInput[] = body?.items ?? []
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
    user_id: null,
    status: 'new',
    total_price: items.reduce((s, i) => s + Number(i.unit_price) * i.quantity, 0).toFixed(2),
    contact_name: String(body.contact_name).trim(),
    contact_phone: String(body.contact_phone).trim(),
    delivery_address: String(body.delivery_address).trim(),
    comment: body.comment ? String(body.comment).trim() : null,
    admin_comment: null,
    created_at: now,
    items: items.map((i, n) => ({ ...i, id: n + 1 })),
    status_history: [{ id: 1, from_status: null, to_status: 'new', comment: null, created_at: now }],
  }
  db.orders.push(order)
  save()
  return order
})

route('GET', '/orders/:id', ({ params }) => {
  const order = db.orders.find(o => o.id === Number(params.id))
  if (!order) throw new ApiError(404, 'Заказ не найден', 'not_found')
  return order
})
