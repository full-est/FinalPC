import type { Build, Category, Component, Order, OrderStatus, User } from '../api/types'
import { BUILDS, CATEGORIES, COMPONENTS } from './seed'
import { ASSEMBLY_FEE } from './compatibility'

/** «База данных» мок-API: хранится в localStorage, чтобы заказы, корзина и правки админки переживали перезагрузку. */

export interface BuildRecord {
  id: number
  name: string
  slug: string | null
  description: string | null
  image_url: string | null
  is_preset: boolean
  is_published: boolean
  owner_id: number | null
  created_at: string
  items: { component_id: number; quantity: number }[]
}

/** В мок-базе пароль лежит открытым текстом — настоящий бэкенд хранит bcrypt-хеш. */
export interface UserRecord extends User { password: string }

export interface CartRecord { items: { id: number; component_id: number | null; build_id: number | null; quantity: number }[] }

export interface DB {
  version: number
  categories: Category[]
  components: Component[]
  builds: BuildRecord[]
  orders: Order[]
  users: UserRecord[]
  carts: Record<string, CartRecord>
  seq: Record<string, number>
}

const KEY = 'pcstore.mock.db'
const VERSION = 1

const DEMO_USERS: UserRecord[] = [
  { id: 1, email: 'admin@example.com', password: 'password123', full_name: 'Администратор', phone: '+7 900 000-00-01', role: 'admin', is_active: true, created_at: '2026-10-18T09:00:00.000Z' },
  { id: 2, email: 'user@example.com', password: 'password123', full_name: 'Иван Петров', phone: '+7 900 123-45-67', role: 'user', is_active: true, created_at: '2026-10-20T12:30:00.000Z' },
]

/** Несколько демо-заказов в разных статусах, чтобы админка и личный кабинет не были пустыми. */
function seedOrders(builds: BuildRecord[], components: Component[]): Order[] {
  const day = 86400000
  const mk = (id: number, userId: number, buildId: number, steps: OrderStatus[], daysAgo: number): Order => {
    const rec = builds.find(b => b.id === buildId)!
    const parts = rec.items.map(i => ({ c: components.find(c => c.id === i.component_id)!, q: i.quantity }))
    const unit = parts.reduce((s, p) => s + Number(p.c.price) * p.q, 0) + ASSEMBLY_FEE
    const start = Date.now() - daysAgo * day
    const chain: OrderStatus[] = ['new', ...steps]
    const status = chain[chain.length - 1]
    const mine = userId === 2
    return {
      id, user_id: userId, status, total_price: unit.toFixed(2),
      contact_name: mine ? 'Иван Петров' : 'Администратор',
      contact_phone: mine ? '+7 900 123-45-67' : '+7 900 000-00-01',
      delivery_address: mine ? 'Москва, ул. Тверская, д. 1, кв. 5' : 'Санкт-Петербург, Невский пр., д. 20',
      comment: null, admin_comment: status === 'shipped' ? 'Трек-номер: 80099912345678' : null,
      created_at: new Date(start).toISOString(),
      items: [{
        id: 1, component_id: null, build_id: rec.id, title: rec.name, unit_price: unit.toFixed(2), quantity: 1,
        composition: parts.map(p => ({ component_id: p.c.id, name: p.c.name, unit_price: p.c.price, quantity: p.q })),
      }],
      status_history: chain.map((to, i) => ({
        id: i + 1, from_status: i === 0 ? null : chain[i - 1], to_status: to, comment: null,
        created_at: new Date(start + i * 5 * 3600000).toISOString(),
      })),
    }
  }
  return [
    mk(1, 2, 2, ['confirmed', 'assembling', 'shipped', 'completed'], 12),
    mk(2, 2, 3, ['confirmed', 'assembling', 'shipped'], 3),
    mk(3, 1, 1, ['confirmed', 'assembling'], 2),
    mk(4, 2, 4, [], 0),
  ]
}

function seed(): DB {
  const categories = CATEGORIES
  const bySlug = Object.fromEntries(categories.map(c => [c.slug, c]))
  const components: Component[] = COMPONENTS.map(s => ({
    id: s.id,
    category_id: bySlug[s.category].id,
    category: bySlug[s.category],
    name: s.name,
    brand: s.brand,
    sku: `${s.category.toUpperCase()}-${String(s.id).padStart(4, '0')}`,
    price: s.price.toFixed(2),
    description: s.description,
    image_url: null,
    specs: s.specs,
    is_active: true,
    stock_quantity: s.stock,
  }))
  const builds: BuildRecord[] = BUILDS.map((b, i) => ({
    id: b.id, name: b.name, slug: b.slug, description: b.description, image_url: null,
    is_preset: true, is_published: true, owner_id: null,
    created_at: new Date(Date.now() - (BUILDS.length - i) * 86400000).toISOString(),
    items: b.items.map(component_id => ({ component_id, quantity: 1 })),
  }))
  return {
    version: VERSION, categories, components, builds,
    orders: seedOrders(builds, components),
    users: DEMO_USERS.map(u => ({ ...u })),
    carts: {},
    seq: { build: 100, component: 1000, order: 1000, user: 100, cartitem: 0 },
  }
}

function load(): DB {
  try {
    const raw = localStorage.getItem(KEY)
    if (raw) {
      const parsed = JSON.parse(raw) as DB
      if (parsed.version === VERSION) {
        // данные, сохранённые до появления авторизации, дополняем недостающими коллекциями
        parsed.users ??= DEMO_USERS.map(u => ({ ...u }))
        parsed.carts ??= {}
        parsed.seq.user ??= 100
        parsed.seq.cartitem ??= 0
        return parsed
      }
    }
  } catch { /* повреждённые данные — пересоздаём */ }
  return seed()
}

export const db: DB = load()

export function save() {
  try { localStorage.setItem(KEY, JSON.stringify(db)) } catch { /* переполнено/недоступно — работаем в памяти */ }
}

export function resetDb() {
  localStorage.removeItem(KEY)
  location.reload()
}

export function nextId(name: string): number {
  db.seq[name] = (db.seq[name] ?? 0) + 1
  return db.seq[name]
}

export const findComponent = (id: number) => db.components.find(c => c.id === id)

export function serializeBuild(rec: BuildRecord): Build {
  const items = rec.items.flatMap(i => {
    const component = findComponent(i.component_id)
    return component ? [{ component, quantity: i.quantity }] : []
  })
  const sum = items.reduce((s, i) => s + Number(i.component.price) * i.quantity, 0)
  return {
    id: rec.id, name: rec.name, slug: rec.slug, description: rec.description, image_url: rec.image_url,
    is_preset: rec.is_preset, is_published: rec.is_published, owner_id: rec.owner_id,
    items, price: (sum + ASSEMBLY_FEE).toFixed(2),
  }
}
