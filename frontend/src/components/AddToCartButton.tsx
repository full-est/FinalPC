import type { Build, Component } from '../api/types'
import { maxQuantity, useCart } from '../hooks/useCart'
import { Icon } from './Icon'

type Props =
  | { type: 'component'; item: Component; size?: 'sm' | 'lg' | 'block' }
  | { type: 'build'; item: Build; size?: 'sm' | 'lg' | 'block' }

export function AddToCartButton(props: Props) {
  const { add } = useCart()
  const { type, item, size = 'sm' } = props
  const product = { type, item } as Parameters<typeof add>[0]
  const out = maxQuantity(product) <= 0
  const cls = size === 'sm' ? 'btn-sm btn-primary' : size === 'lg' ? 'btn-lg btn-primary' : 'btn-primary btn-block btn-lg'

  return (
    <button className={`btn ${cls}`} disabled={out} onClick={() => add(product)} aria-label={`Добавить в корзину: ${item.name}`}>
      <Icon name="cart" size={size === 'sm' ? 16 : 18} /> {size === 'sm' ? '' : 'В корзину'}
    </button>
  )
}
