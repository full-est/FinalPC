import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api } from '../api'
import type { Build, Component } from '../api/types'
import { useToast } from '../components/Toast'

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
  add: (product: Product, quantity?: number) => boolean
  setQuantity: (key: string, quantity: number) => void
  remove: (key: string) => void
  clear: () => void
}

const KEY = 'pcstore.cart'
const lineKey = (l: { type: string; id: number }) => `${l.type}-${l.id}`

function readLines(): Line[] {
  try {
    const parsed = JSON.parse(localStorage.getItem(KEY) ?? '[]')
    return Array.isArray(parsed) ? parsed : []
  } catch { return [] }
}

export function maxQuantity(p: Product): number {
  if (p.type === 'component') return p.item.stock_quantity
  return Math.min(...p.item.items.map(i => Math.floor(i.component.stock_quantity / i.quantity)), 99)
}

const CartContext = createContext<CartContextValue | null>(null)

export function useCart() {
  const ctx = useContext(CartContext)
  if (!ctx) throw new Error('useCart вне CartProvider')
  return ctx
}

/**
 * Корзина гостя. Хранится в localStorage (только id и количество), данные товаров подгружаются из API,
 * поэтому цены и остатки всегда актуальны. При появлении авторизации корзина переедет на сервер (/cart).
 */
export function CartProvider({ children }: { children: ReactNode }) {
  const toast = useToast()
  const [lines, setLines] = useState<Line[]>(readLines)
  const [products, setProducts] = useState<Record<string, Component | Build>>({})
  const [loading, setLoading] = useState(lines.length > 0)

  useEffect(() => {
    try { localStorage.setItem(KEY, JSON.stringify(lines)) } catch { /* работаем без сохранения */ }
  }, [lines])

  useEffect(() => {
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
  }, [lines.map(lineKey).join(',')])

  const rows = useMemo<CartRow[]>(() => lines.flatMap(l => {
    const item = products[lineKey(l)]
    if (!item) return []
    const isComponent = l.type === 'component'
    const component = isComponent ? (item as Component) : undefined
    const build = isComponent ? undefined : (item as Build)
    const unitPrice = Number(item.price)
    const max = maxQuantity(isComponent ? { type: 'component', item: item as Component } : { type: 'build', item: item as Build })
    return [{
      key: lineKey(l), type: l.type, quantity: l.quantity, component, build,
      title: item.name, unitPrice, lineTotal: unitPrice * l.quantity, max,
    }]
  }), [lines, products])

  const add = useCallback((product: Product, quantity = 1) => {
    const max = maxQuantity(product)
    const k = lineKey({ type: product.type, id: product.item.id })
    const current = lines.find(l => lineKey(l) === k)?.quantity ?? 0
    if (max <= 0 || current >= max) {
      toast(max <= 0 ? 'Товара нет в наличии' : `В наличии только ${max} шт.`, 'error')
      return false
    }
    setProducts(prev => ({ ...prev, [k]: product.item }))
    setLines(prev => {
      const exists = prev.some(l => lineKey(l) === k)
      const qty = Math.min(current + quantity, max)
      return exists ? prev.map(l => lineKey(l) === k ? { ...l, quantity: qty } : l) : [...prev, { type: product.type, id: product.item.id, quantity: qty }]
    })
    toast(`«${product.item.name}» добавлено в корзину`)
    return true
  }, [lines, toast])

  const setQuantity = useCallback((key: string, quantity: number) => {
    setLines(prev => prev.map(l => lineKey(l) === key ? { ...l, quantity: Math.max(1, quantity) } : l))
  }, [])
  const remove = useCallback((key: string) => setLines(prev => prev.filter(l => lineKey(l) !== key)), [])
  const clear = useCallback(() => setLines([]), [])

  const value = useMemo<CartContextValue>(() => ({
    rows, loading,
    count: rows.reduce((s, r) => s + r.quantity, 0),
    total: rows.reduce((s, r) => s + r.lineTotal, 0),
    add, setQuantity, remove, clear,
  }), [rows, loading, add, setQuantity, remove, clear])

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}
