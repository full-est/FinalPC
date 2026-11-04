import { Link } from 'react-router-dom'
import { useCart } from '../hooks/useCart'
import { Icon } from './Icon'
import '../styles/cart.css'

export function HeaderActions() {
  const { count } = useCart()
  return (
    <>
      <Link to="/admin" className="btn btn-ghost btn-sm">Админка</Link>
      <Link to="/cart" className="btn btn-icon cart-btn" aria-label={`Корзина, товаров: ${count}`}>
        <Icon name="cart" size={20} />
        {count > 0 && <span className="cart-count">{count}</span>}
      </Link>
    </>
  )
}
