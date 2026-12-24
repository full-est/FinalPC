import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { api } from '../api'
import { storageKey } from '../api/client'
import type { Build, Cart, Component } from '../api/types'
import { useToast } from '../components/Toast'
import { useAuth } from './useAuth'

type Product = { type: 'component'; item: Component } | { type: 'build'; item: Build }

interface Line { type: 'component' | 'build'; id: number; quantity: number }

export interface CartRow {
  key: string
  type: 'component' | 'build'
  quantity: number
  component?: Component
  build?: Build
  title: string
  unitPrice: number
  lineTotal: number
  /** Сколько штук можно заказать с учётом остатков. */
  max: number
}

interface CartContextValue {
  rows: CartRow[]
  count: number
  total: number
  loading: boolean
  add: (product: Product, quantity?: number) => Promise<boolean>
  setQuantity: (key: string, quantity: number) => Promise<void>
  remove: (key: string) => Promise<void>
  clear: () => Promise<void>
  afterCheckout: () => void
}

const KEY = storageKey('cart')
const lineKey = (l: { type: string; id: number }) => `${l.type}-${l.id}`

function readLines(): Line[] {
  try {
    const parsed = JSON.parse(localStorage.getItem(KEY) ?? '[]')
    return Array.isArray(parsed) ? parsed : []
  } catch { return [] }
}

export function maxQuantity(p: Product): number {
  if (p.type === 'component') return p.item.is_active ? Math.min(99, p.item.stock_quantity) : 0
  if (p.item.is_available === false || !p.item.items.length) return 0
  return Math.min(...p.item.items.map(i => Math.floor(i.component.stock_quantity / i.quantity)), 99)
}

const CartContext = createContext<CartContextValue | null>(null)

export function useCart() {
  const ctx = useContext(CartContext)
  if (!ctx) throw new Error('useCart вне CartProvider')
  return ctx
}

const errText = (e: unknown) => (e instanceof Error ? e.message : 'Не удалось обновить корзину')

/**
 * Две корзины с одним интерфейсом:
 *  - гость — localStorage (только id и количество, товары подгружаются из API, поэтому цены и остатки актуальны);
 *  - пользователь — серверная корзина (/cart). При входе товары гостя переносятся в неё.
 */
export function CartProvider({ children }: { children: ReactNode }) {
  const toast = useToast()
  const { user, ready } = useAuth()
  const userId = user?.id ?? null

  const [lines, setLines] = useState<Line[]>(readLines)
  const [products, setProducts] = useState<Record<string, Component | Build>>({})
  const [server, setServer] = useState<Cart | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadedFor, setLoadedFor] = useState<number | null>(null)
  const linesRef = useRef(lines)
  linesRef.current = lines

  useEffect(() => {
    try { localStorage.setItem(KEY, JSON.stringify(lines)) } catch { /* работаем без сохранения */ }
  }, [lines])

  /* ---------- серверная корзина ---------- */

  useEffect(() => {
    if (!ready) return
    if (userId === null) { setServer(null); setLoadedFor(null); return }
    let cancelled = false
    setLoading(true)
    ;(async () => {
      const local = linesRef.current
      let merged = 0
      for (const l of local) {
        if (cancelled) return
        try {
          await api.addCartItem(l.type === 'component' ? { component_id: l.id, quantity: l.quantity } : { build_id: l.id, quantity: l.quantity })
          setLines(prev => prev.filter(row => lineKey(row) !== lineKey(l)))
          merged++
        } catch { /* позиция недоступна или нет остатка — пропускаем */ }
      }
      if (cancelled) return
      if (merged < local.length) toast('Часть товаров не перенесена. Они остались в корзине браузера.', 'error')
      const cart = await api.cart()
      if (cancelled) return
      setServer(cart)
      if (merged) toast('Товары из корзины браузера добавлены в вашу корзину', 'info')
    })().catch(e => toast(errText(e), 'error')).finally(() => { if (!cancelled) { setLoadedFor(userId); setLoading(false) } })
    return () => { cancelled = true }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId, ready])

  /* ---------- гостевая корзина: подгрузка товаров ---------- */

  useEffect(() => {
    if (!ready || userId !== null) return
    const missing = lines.filter(l => !products[lineKey(l)])
    if (!missing.length) { setLoading(false); return }
    let cancelled = false
    Promise.allSettled(missing.map(l => l.type === 'component' ? api.component(l.id) : api.build(l.id))).then(results => {
      if (cancelled) return
      const loaded: Record<string, Component | Build> = {}
      const gone: string[] = []
      results.forEach((r, i) => {
        const k = lineKey(missing[i])
        if (r.status === 'fulfilled') loaded[k] = r.value
        else if ((r.reason as { status?: number }).status === 404) gone.push(k)
      })
      setProducts(prev => ({ ...prev, ...loaded }))
      if (gone.length) {
        setLines(prev => prev.filter(l => !gone.includes(lineKey(l))))
        toast('Некоторые товары в корзине больше недоступны и были удалены', 'info')
      }
      setLoading(false)
    })
    return () => { cancelled = true }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lines.map(lineKey).join(','), ready, userId])

  /* ---------- строки для интерфейса ---------- */

  const rows = useMemo<CartRow[]>(() => {
    const toRow = (key: string, quantity: number, item: Component | Build, isComponent: boolean): CartRow => {
      const unitPrice = Number(item.price)
      const product: Product = isComponent ? { type: 'component', item: item as Component } : { type: 'build', item: item as Build }
      return {
        key, quantity, type: product.type,
        component: isComponent ? (item as Component) : undefined,
        build: isComponent ? undefined : (item as Build),
        title: item.name, unitPrice, lineTotal: unitPrice * quantity, max: maxQuantity(product),
      }
    }
    if (userId !== null) {
      return (server?.items ?? []).flatMap(l => {
        const item = l.component ?? l.build
        if (!item) return []
        const row = toRow(`s${l.id}`, l.quantity, item, !!l.component)
        return [{ ...row, unitPrice: Number(l.unit_price), lineTotal: Number(l.line_total) }]
      })
    }
    return lines.flatMap(l => {
      const item = products[lineKey(l)]
      return item ? [toRow(lineKey(l), l.quantity, item, l.type === 'component')] : []
    })
  }, [userId, server, lines, products])

  /* ---------- действия ---------- */

  const serverCall = useCallback(async (fn: () => Promise<Cart>, ok?: string): Promise<boolean> => {
    try { setServer(await fn()); if (ok) toast(ok); return true } catch (e) { toast(errText(e), 'error'); return false }
  }, [toast])

  const add = useCallback(async (product: Product, quantity = 1) => {
    const max = maxQuantity(product)
    const k = lineKey({ type: product.type, id: product.item.id })
    const current = userId !== null
      ? rows.find(r => r.type === product.type && (r.component ?? r.build)?.id === product.item.id)?.quantity ?? 0
      : lines.find(l => lineKey(l) === k)?.quantity ?? 0
    if (max <= 0 || current >= max) {
      toast(max <= 0 ? 'Товара нет в наличии' : `В наличии только ${max} шт.`, 'error')
      return false
    }
    const message = `«${product.item.name}» добавлено в корзину`
    if (userId !== null) {
      return serverCall(() => api.addCartItem(product.type === 'component'
        ? { component_id: product.item.id, quantity } : { build_id: product.item.id, quantity }), message)
    }
    setProducts(prev => ({ ...prev, [k]: product.item }))
    setLines(prev => {
      const exists = prev.some(l => lineKey(l) === k)
      const qty = Math.min(current + quantity, max)
      return exists ? prev.map(l => lineKey(l) === k ? { ...l, quantity: qty } : l) : [...prev, { type: product.type, id: product.item.id, quantity: qty }]
    })
    toast(message)
    return true
  }, [userId, rows, lines, toast, serverCall])

  const setQuantity = useCallback(async (key: string, quantity: number) => {
    const q = Math.max(1, quantity)
    if (userId !== null) { await serverCall(() => api.setCartItem(Number(key.slice(1)), q)); return }
    setLines(prev => prev.map(l => lineKey(l) === key ? { ...l, quantity: q } : l))
  }, [userId, serverCall])

  const remove = useCallback(async (key: string) => {
    if (userId !== null) { await serverCall(() => api.removeCartItem(Number(key.slice(1)))); return }
    setLines(prev => prev.filter(l => lineKey(l) !== key))
  }, [userId, serverCall])

  const clear = useCallback(async () => {
    if (userId !== null) { await serverCall(() => api.clearCart()); return }
    setLines([])
  }, [userId, serverCall])

  const value = useMemo<CartContextValue>(() => ({
    rows, loading: !ready || loading || userId !== loadedFor,
    count: rows.reduce((s, r) => s + r.quantity, 0),
    total: userId !== null && server ? Number(server.total_price) : rows.reduce((s, r) => s + r.lineTotal, 0),
    afterCheckout: () => setServer({ items: [], total_price: "0.00", total_quantity: 0 }),
    add, setQuantity, remove, clear,
  }), [rows, ready, server, userId, loadedFor, loading, add, setQuantity, remove, clear])

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}
