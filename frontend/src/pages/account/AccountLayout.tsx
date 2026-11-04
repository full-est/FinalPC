import { NavLink, Outlet } from 'react-router-dom'
import { Icon, type IconName } from '../../components/Icon'
import { useAuth } from '../../hooks/useAuth'
import '../../styles/catalog.css'
import '../../styles/builds.css'
import '../../styles/cart.css'
import '../../styles/admin.css'
import '../../styles/auth.css'

const LINKS: { to: string; label: string; icon: IconName; end?: boolean }[] = [
  { to: '/account', label: 'Профиль', icon: 'user', end: true },
  { to: '/account/orders', label: 'Мои заказы', icon: 'package' },
  { to: '/account/configurations', label: 'Мои сборки', icon: 'wrench' },
]

export default function AccountLayout() {
  const { user } = useAuth()
  const name = user?.full_name || user?.email || ''
  return (
    <div className="container page">
      <div className="account">
        <nav className="card admin-nav" aria-label="Личный кабинет">
          <div className="profile-head">
            <span className="avatar">{name.charAt(0).toUpperCase()}</span>
            <div style={{ minWidth: 0 }}><strong>{name}</strong><span>{user?.email}</span></div>
          </div>
          {LINKS.map(l => (
            <NavLink key={l.to} to={l.to} end={l.end} className={({ isActive }) => `admin-link ${isActive ? 'active' : ''}`}>
              <Icon name={l.icon} size={18} /> {l.label}
            </NavLink>
          ))}
        </nav>
        <div className="admin-content"><Outlet /></div>
      </div>
    </div>
  )
}
