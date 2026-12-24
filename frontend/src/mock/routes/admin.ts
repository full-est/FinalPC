import { ApiError } from '../../api/errors'
import type { Component, OrderStatus } from '../../api/types'
import { NEXT_STATUS } from '../../lib/status'
import { checkConfiguration } from '../compatibility'
import { db, findComponent, nextId, save, serializeBuild } from '../db'
import { paginate, route } from '../router'
import { requireAdmin } from '../auth'
import { resolveItems } from './configurator'
import { restock } from './orders'

/* ---------- Категории ---------- */

route('GET', '/admin/categories', () => db.categories)

route('POST', '/admin/categories', ({ body }) => {
  const slug = String(body?.slug ?? '').trim().toLowerCase()
  const name = String(body?.name ?? '').trim()
  if (!slug || !name) throw new ApiError(422, 'Укажите slug и название', 'validation_error')
  if (db.categories.some(c => c.slug === slug)) throw new ApiError(409, 'Категория с таким slug уже есть', 'already_exists')
  const cat = { id: nextId('category') + 100, slug, name }
  db.categories.push(cat)
  save()
  return cat
})

route('PATCH', '/admin/categories/:id', ({ params, body }) => {
  const cat = db.categories.find(c => c.id === Number(params.id))
  if (!cat) throw new ApiError(404, 'Категория не найдена', 'not_found')
  if (body?.slug && db.categories.some(c => c.slug === body.slug && c.id !== cat.id)) throw new ApiError(409, 'Категория с таким slug уже есть', 'already_exists')
  if (body?.name) cat.name = String(body.name)
  if (body?.slug) cat.slug = String(body.slug)
  save()
  return cat
})

route('DELETE', '/admin/categories/:id', ({ params }) => {
  const id = Number(params.id)
  if (db.components.some(c => c.category_id === id)) throw new ApiError(409, 'В категории есть товары — удалить её нельзя', 'conflict')
  db.categories = db.categories.filter(c => c.id !== id)
  save()
  return null
})

/* ---------- Комплектующие и склад ---------- */

route('GET', '/admin/components', ({ query }) => {
  const q = String(query.search ?? '').trim().toLowerCase()
  let list = [...db.components]
  if (query.category) list = list.filter(c => c.category?.slug === query.category)
  if (q) list = list.filter(c => `${c.name} ${c.brand} ${c.sku}`.toLowerCase().includes(q))
  if (String(query.is_active) === 'true') list = list.filter(c => c.is_active)
  if (String(query.is_active) === 'false') list = list.filter(c => !c.is_active)
  if (String(query.low_stock) === 'true') list = list.filter(c => c.stock_quantity <= 5)
  list.sort((a, b) => b.id - a.id)
  return paginate(list, query, 15)
})

route('GET', '/admin/components/:id', ({ params }) => {
  const c = findComponent(Number(params.id))
  if (!c) throw new ApiError(404, 'Комплектующая не найдена', 'not_found')
  return c
})

function applyComponentFields(c: Component, body: Record<string, any>) {
  if (body.category_id !== undefined) {
    const cat = db.categories.find(k => k.id === Number(body.category_id))
    if (!cat) throw new ApiError(404, 'Категория не найдена', 'not_found')
    c.category_id = cat.id
    c.category = cat
  }
  for (const f of ['name', 'brand', 'description', 'image_url'] as const) if (body[f] !== undefined) c[f] = body[f] || (f === 'name' || f === 'brand' ? c[f] : null)
  if (body.price !== undefined) {
    if (!(Number(body.price) > 0)) throw new ApiError(422, 'Цена должна быть больше нуля', 'validation_error')
    c.price = Number(body.price).toFixed(2)
  }
  if (body.specs !== undefined) c.specs = body.specs
  if (body.is_active !== undefined) c.is_active = !!body.is_active
}

route('POST', '/admin/components', ({ body }) => {
  const sku = String(body?.sku ?? '').trim()
  if (!sku || !String(body?.name ?? '').trim() || !String(body?.brand ?? '').trim() || !(Number(body?.price) > 0) || !body?.category_id) {
    throw new ApiError(422, 'Заполните категорию, название, бренд, артикул и цену', 'validation_error')
  }
  if (db.components.some(c => c.sku === sku)) throw new ApiError(409, 'Артикул уже используется', 'already_exists')
  const c: Component = {
    id: nextId('component'), category_id: 0, name: '', brand: '', sku, price: '0', description: null, image_url: null,
    specs: {}, is_active: true, stock_quantity: Math.max(0, Number(body.stock_quantity) || 0),
  }
  applyComponentFields(c, body)
  db.components.push(c)
  save()
  return c
})

route('PATCH', '/admin/components/:id', ({ params, body }) => {
  const c = findComponent(Number(params.id))
  if (!c) throw new ApiError(404, 'Комплектующая не найдена', 'not_found')
  if (body?.sku && body.sku !== c.sku) {
    if (db.components.some(x => x.sku === body.sku)) throw new ApiError(409, 'Артикул уже используется', 'already_exists')
    c.sku = String(body.sku)
  }
  applyComponentFields(c, body ?? {})
  save()
  return c
})

route('DELETE', '/admin/components/:id', ({ params }) => {
  const id = Number(params.id)
  if (db.builds.some(b => b.items.some(i => i.component_id === id))) {
    throw new ApiError(409, 'Товар входит в сборки — скройте его (is_active = false) вместо удаления', 'conflict')
  }
  db.components = db.components.filter(c => c.id !== id)
  save()
  return null
})

route('PUT', '/admin/components/:id/stock', ({ params, body }) => {
  const c = findComponent(Number(params.id))
  if (!c) throw new ApiError(404, 'Комплектующая не найдена', 'not_found')
  const qty = Number(body?.quantity)
  if (!Number.isInteger(qty) || qty < 0) throw new ApiError(422, 'Остаток — целое число, не меньше нуля', 'validation_error')
  c.stock_quantity = qty
  save()
  return c
})

route('POST', '/admin/components/:id/stock/adjust', ({ params, body }) => {
  const c = findComponent(Number(params.id))
  if (!c) throw new ApiError(404, 'Комплектующая не найдена', 'not_found')
  const delta = Number(body?.delta)
  if (!Number.isInteger(delta) || delta === 0) throw new ApiError(422, 'Укажите целое число, не равное нулю', 'validation_error')
  if (c.stock_quantity + delta < 0) throw new ApiError(400, 'Остаток не может стать отрицательным', 'business_rule_violation')
  c.stock_quantity += delta
  save()
  return c
})

/* ---------- Готовые сборки ---------- */

function validateBuildItems(items: { component_id: number; quantity: number }[] | undefined) {
  const check = checkConfiguration(resolveItems(items))
  if (!check.complete) throw new ApiError(400, 'В сборке должны быть все обязательные комплектующие', 'business_rule_violation')
  const errors = check.issues.filter(i => i.severity === 'error' && !i.message.includes('нет в наличии'))
  if (errors.length) throw new ApiError(400, `Сборка несовместима: ${errors.map(e => e.message).join('; ')}`, 'business_rule_violation', errors)
}

route('GET', '/admin/builds', ({ query }) => {
  const list = db.builds.filter(b => b.is_preset).sort((a, b) => b.id - a.id).map(serializeBuild)
  return paginate(list, query, 15)
})

route('GET', '/admin/builds/:id', ({ params }) => {
  const rec = db.builds.find(b => b.id === Number(params.id) && b.is_preset)
  if (!rec) throw new ApiError(404, 'Сборка не найдена', 'not_found')
  return serializeBuild(rec)
})

route('POST', '/admin/builds', ({ body }) => {
  if (!String(body?.name ?? '').trim()) throw new ApiError(422, 'Укажите название сборки', 'validation_error')
  validateBuildItems(body?.items)
  const rec = {
    id: nextId('build'), name: String(body.name).trim(), slug: body.slug ? String(body.slug) : null,
    description: body.description || null, image_url: body.image_url || null,
    is_preset: true, is_published: !!body.is_published, owner_id: null, created_at: new Date().toISOString(),
    items: body.items.map((i: { component_id: number; quantity: number }) => ({ component_id: i.component_id, quantity: i.quantity || 1 })),
  }
  if (rec.slug && db.builds.some(b => b.slug === rec.slug)) throw new ApiError(409, 'Slug уже используется', 'already_exists')
  db.builds.push(rec)
  save()
  return serializeBuild(rec)
})

route('PATCH', '/admin/builds/:id', ({ params, body }) => {
  const rec = db.builds.find(b => b.id === Number(params.id) && b.is_preset)
  if (!rec) throw new ApiError(404, 'Сборка не найдена', 'not_found')
  if (body?.items) { validateBuildItems(body.items); rec.items = body.items.map((i: { component_id: number; quantity: number }) => ({ component_id: i.component_id, quantity: i.quantity || 1 })) }
  if (body?.name !== undefined) rec.name = String(body.name)
  if (body?.description !== undefined) rec.description = body.description || null
  if (body?.is_published !== undefined) rec.is_published = !!body.is_published
  save()
  return serializeBuild(rec)
})

route('DELETE', '/admin/builds/:id', ({ params }) => {
  db.builds = db.builds.filter(b => !(b.id === Number(params.id) && b.is_preset))
  save()
  return null
})

/* ---------- Заказы ---------- */

const findOrder = (id: string) => {
  const o = db.orders.find(x => x.id === Number(id))
  if (!o) throw new ApiError(404, 'Заказ не найден', 'not_found')
  return o
}

route('GET', '/admin/orders', ({ query }) => {
  let list = [...db.orders]
  if (query.status) list = list.filter(o => o.status === query.status)
  if (query.user_id) list = list.filter(o => o.user_id === Number(query.user_id))
  if (query.created_from) list = list.filter(o => o.created_at >= String(query.created_from))
  if (query.created_to) list = list.filter(o => o.created_at <= `${query.created_to}T23:59:59.999Z`)
  const q = String(query.search ?? '').trim().toLowerCase()
  if (q) list = list.filter(o => `${o.id} ${o.contact_name} ${o.contact_phone}`.toLowerCase().includes(q))
  list.sort((a, b) => b.id - a.id)
  return paginate(list, query, 10)
})

route('GET', '/admin/orders/summary', () => ({
  total: db.orders.length,
  new: db.orders.filter(o => o.status === 'new').length,
  in_progress: db.orders.filter(o => ['confirmed', 'assembling', 'shipped'].includes(o.status)).length,
  revenue: db.orders.filter(o => o.status === 'completed').reduce((s, o) => s + Number(o.total_price), 0).toFixed(2),
}))

route('GET', '/admin/orders/:id', ({ params }) => findOrder(params.id))

route('PATCH', '/admin/orders/:id', ({ params, body }) => {
  const o = findOrder(params.id)
  o.admin_comment = body?.admin_comment ? String(body.admin_comment) : null
  save()
  return o
})

route('PATCH', '/admin/orders/:id/status', ({ token, params, body }) => {
  const admin = requireAdmin(token)
  const o = findOrder(params.id)
  const next = body?.status as OrderStatus
  if (!NEXT_STATUS[o.status].includes(next)) {
    throw new ApiError(409, `Нельзя перевести заказ из «${o.status}» в «${next}»`, 'conflict')
  }
  if (next === 'cancelled') restock(o)
  o.status_history.push({
    id: o.status_history.length + 1, from_status: o.status, to_status: next,
    comment: body?.comment ? String(body.comment) : null, created_at: new Date().toISOString(), changed_by_id: admin.id,
  })
  o.status = next
  save()
  return o
})
