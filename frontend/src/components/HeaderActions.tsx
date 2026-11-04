import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { useCart } from '../hooks/useCart'
import { Icon } from './Icon'
import '../styles/cart.css'
import '../styles/auth.css'

function UserMenu() {
  const { user, isAdmin, logout } = useAuth()
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const navigate = useNavigate()
  const { pathname } = useLocation()

  useEffect(() => { setOpen(false) }, [pathname])
  useEffect(() => {
    if (!open) return
    const onDown = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node)) setOpen(false) }
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setOpen(false) }
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => { document.removeEventListener('mousedown', onDown); document.removeEventListener('keydown', onKey) }
  }, [open])

  if (!user) return null
  const name = user.full_name || user.email

  return (
    <div className="user-menu" ref={ref}>
      <button className="user-btn" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen(o => !o)}>
        <span className="avatar">{name.charAt(0).toUpperCase()}</span>
        <span>{name}</span>
        <Icon name="chevronDown" size={16} />
      </button>
      {open && (
        <div className="dropdown" role="menu">
          <div className="dd-head">{user.email}</div>
          <Link to="/account" role="menuitem"><Icon name="user" size={17} /> Профиль</Link>
          <Link to="/account/orders" role="menuitem"><Icon name="package" size={17} /> Мои заказы</Link>
          <Link to="/account/configurations" role="menuitem"><Icon name="wrench" size={17} /> Мои сборки</Link>
          {isAdmin && <Link to="/admin" role="menuitem"><Icon name="list" size={17} /> Админ-панель</Link>}
          <button role="menuitem" onClick={() => { logout(); navigate('/') }}><Icon name="logout" size={17} /> Выйти</button>
        </div>
      )}
    </div>
  )
}

export function HeaderActions() {
  const { count } = useCart()
  const { user, ready } = useAuth()
  const { pathname, search } = useLocation()

  return (
    <>
      <Link to="/cart" className="btn btn-icon cart-btn" aria-label={`Корзина, товаров: ${count}`}>
        <Icon name="cart" size={20} />
        {count > 0 && <span className="cart-count">{count}</span>}
      </Link>
      {ready && (user
        ? <UserMenu />
        : <Link to={`/login${pathname === '/' || pathname === '/login' || pathname === '/register' ? '' : `?next=${encodeURIComponent(pathname + search)}`}`} className="btn btn-sm">Войти</Link>)}
    </>
  )
}
