import { ApiError } from '../../api/errors'
import type { Cart, CartLine } from '../../api/types'
import { requireUser } from '../auth'
import { db, findComponent, nextId, save, serializeBuild } from '../db'
import { route } from '../router'

export function cartOf(userId: number) {
  return (db.carts[userId] ??= { items: [] })
}

export function serializeCart(userId: number): Cart {
  const items: CartLine[] = cartOf(userId).items.flatMap(it => {
    const component = it.component_id ? findComponent(it.component_id) ?? null : null
    const rec = it.build_id ? db.builds.find(b => b.id === it.build_id) : undefined
    const build = rec ? serializeBuild(rec) : null
    if (!component && !build) return []
    const unit = Number((component ?? build)!.price)
    return [{ id: it.id, quantity: it.quantity, component, build, unit_price: unit.toFixed(2), line_total: (unit * it.quantity).toFixed(2) }]
  })
  return {
    items,
    total_price: items.reduce((s, i) => s + Number(i.line_total), 0).toFixed(2),
    total_quantity: items.reduce((s, i) => s + i.quantity, 0),
  }
}

/** Сколько штук позиции можно положить в корзину с учётом остатков. */
function limitFor(it: { component_id: number | null; build_id: number | null }): number {
  if (it.component_id) return findComponent(it.component_id)?.stock_quantity ?? 0
  const rec = db.builds.find(b => b.id === it.build_id)
  if (!rec) return 0
  return Math.min(...serializeBuild(rec).items.map(i => Math.floor(i.component.stock_quantity / i.quantity)), 99)
}

route('GET', '/cart', ({ token }) => serializeCart(requireUser(token).id))

route('DELETE', '/cart', ({ token }) => {
  const user = requireUser(token)
  cartOf(user.id).items = []
  save()
  return serializeCart(user.id)
})

route('POST', '/cart/items', ({ token, body }) => {
  const user = requireUser(token)
  const cart = cartOf(user.id)
  const component_id = body?.component_id ?? null
  const build_id = body?.build_id ?? null
  if ((component_id === null) === (build_id === null)) throw new ApiError(422, 'Укажите комплектующую или сборку', 'validation_error')
  const exists = component_id ? findComponent(component_id)?.is_active : db.builds.some(b => b.id === build_id)
  if (!exists) throw new ApiError(404, 'Товар не найден', 'not_found')

  const qty = Math.max(1, Number(body?.quantity) || 1)
  const line = cart.items.find(i => i.component_id === component_id && i.build_id === build_id)
  const total = (line?.quantity ?? 0) + qty
  if (total > limitFor({ component_id, build_id })) throw new ApiError(409, 'Недостаточно товара на складе', 'insufficient_stock')

  if (line) line.quantity = total
  else cart.items.push({ id: nextId('cartitem'), component_id, build_id, quantity: qty })
  save()
  return serializeCart(user.id)
})

route('PATCH', '/cart/items/:id', ({ token, params, body }) => {
  const user = requireUser(token)
  const line = cartOf(user.id).items.find(i => i.id === Number(params.id))
  if (!line) throw new ApiError(404, 'Позиция корзины не найдена', 'not_found')
  const qty = Number(body?.quantity)
  if (!Number.isInteger(qty) || qty < 1) throw new ApiError(422, 'Количество — целое число от 1', 'validation_error')
  if (qty > limitFor(line)) throw new ApiError(409, 'Недостаточно товара на складе', 'insufficient_stock')
  line.quantity = qty
  save()
  return serializeCart(user.id)
})

route('DELETE', '/cart/items/:id', ({ token, params }) => {
  const user = requireUser(token)
  const cart = cartOf(user.id)
  cart.items = cart.items.filter(i => i.id !== Number(params.id))
  save()
  return serializeCart(user.id)
})
